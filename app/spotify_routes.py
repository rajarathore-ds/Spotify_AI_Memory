import asyncio
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SpotifyConnection, SpotifyPlayHistory

load_dotenv()

router = APIRouter(prefix="/api/spotify", tags=["Spotify"])

# Spotify API URLs
AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
PROFILE_URL = "https://api.spotify.com/v1/me"
TOP_ITEMS_URL = "https://api.spotify.com/v1/me/top"
RECENTLY_PLAYED_URL = "https://api.spotify.com/v1/me/player/recently-played"

# Permissions requested from Spotify
SCOPES = [
    "user-read-private",
    "user-read-email",
    "user-top-read",
    "user-read-recently-played",
    "playlist-read-private",
    "playlist-read-collaborative",
    "user-library-read",
]

VALID_TIME_RANGES = ["short_term", "medium_term", "long_term"]

# How often the background task syncs listening history
AUTO_SYNC_INTERVAL_SECONDS = 60

# Prevents two syncs (manual, frontend auto-sync, background loop)
# from running at the same time and inserting duplicate rows
_sync_lock = asyncio.Lock()


# ==========================================
# 1. SPOTIFY CONFIGURATION
# ==========================================

def get_spotify_config():
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")

    if not client_id or not client_secret or not redirect_uri:
        raise HTTPException(
            status_code=500,
            detail="Spotify credentials are missing from .env"
        )

    return client_id, client_secret, redirect_uri


# ==========================================
# 2. GET OR CREATE SPOTIFY CONNECTION
# ==========================================

def get_connection(db: Session):
    connection = (
        db.query(SpotifyConnection)
        .filter(SpotifyConnection.id == 1)
        .first()
    )

    if connection is None:
        connection = SpotifyConnection(id=1)
        db.add(connection)
        db.commit()
        db.refresh(connection)

    return connection


# ==========================================
# 3. SPOTIFY LOGIN
# ==========================================

@router.get("/login")
def spotify_login(db: Session = Depends(get_db)):

    client_id, client_secret, redirect_uri = get_spotify_config()

    state = secrets.token_urlsafe(32)

    connection = get_connection(db)
    connection.pending_state = state
    db.commit()

    params = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "scope": " ".join(SCOPES),
        "state": state,
    }

    login_url = f"{AUTH_URL}?{urlencode(params)}"

    return RedirectResponse(url=login_url, status_code=302)


# ==========================================
# 4. SPOTIFY CALLBACK
# ==========================================

@router.get("/callback")
async def spotify_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db)
):

    client_id, client_secret, redirect_uri = get_spotify_config()

    if error:
        return RedirectResponse(
            url="/?spotify=authorization_failed",
            status_code=303
        )

    connection = get_connection(db)

    if (
        not code
        or not state
        or not connection.pending_state
        or not secrets.compare_digest(state, connection.pending_state)
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid Spotify authorization state. Please try again."
        )

    connection.pending_state = None
    db.commit()

    token_data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:

            token_response = await client.post(
                TOKEN_URL,
                data=token_data,
                auth=(client_id, client_secret),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

            if token_response.status_code != 200:
                raise HTTPException(
                    status_code=502,
                    detail="Spotify token exchange failed."
                )

            tokens = token_response.json()
            access_token = tokens.get("access_token")

            if not access_token:
                raise HTTPException(
                    status_code=502,
                    detail="Spotify did not return an access token."
                )

            profile_response = await client.get(
                PROFILE_URL,
                headers={"Authorization": f"Bearer {access_token}"},
            )

            if profile_response.status_code != 200:
                raise HTTPException(
                    status_code=502,
                    detail="Could not retrieve Spotify profile."
                )

            profile = profile_response.json()

        # Save Spotify profile
        connection.spotify_user_id = profile.get("id")
        connection.display_name = profile.get("display_name")
        connection.email = profile.get("email")
        connection.country = profile.get("country")
        connection.product = profile.get("product")

        # Save tokens in PostgreSQL
        connection.access_token = tokens.get("access_token")
        connection.refresh_token = (
            tokens.get("refresh_token") or connection.refresh_token
        )
        connection.token_type = tokens.get("token_type")
        connection.scope = tokens.get("scope")

        connection.expires_at = (
            datetime.now(timezone.utc)
            + timedelta(seconds=int(tokens.get("expires_in", 3600)))
        )

        db.commit()

        print("Spotify account connected successfully.")

        return RedirectResponse(url="/?spotify=connected", status_code=303)

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        print("Spotify callback error:", str(exc))

        return RedirectResponse(
            url="/?spotify=connection_failed",
            status_code=303
        )


# ==========================================
# 5. REFRESH SPOTIFY ACCESS TOKEN
# ==========================================

async def refresh_spotify_token(connection: SpotifyConnection, db: Session):

    client_id, client_secret, redirect_uri = get_spotify_config()

    if not connection.refresh_token:
        raise HTTPException(
            status_code=401,
            detail="Spotify refresh token unavailable. Reconnect Spotify."
        )

    refresh_data = {
        "grant_type": "refresh_token",
        "refresh_token": connection.refresh_token,
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:

            response = await client.post(
                TOKEN_URL,
                data=refresh_data,
                auth=(client_id, client_secret),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=401,
                detail="Spotify token refresh failed. Reconnect Spotify."
            )

        tokens = response.json()

        connection.access_token = tokens["access_token"]

        if tokens.get("refresh_token"):
            connection.refresh_token = tokens["refresh_token"]

        connection.token_type = tokens.get("token_type")
        connection.scope = tokens.get("scope") or connection.scope

        connection.expires_at = (
            datetime.now(timezone.utc)
            + timedelta(seconds=int(tokens.get("expires_in", 3600)))
        )

        db.commit()

        return connection.access_token

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        print("Spotify refresh error:", str(exc))

        raise HTTPException(
            status_code=502,
            detail="Could not refresh Spotify access token."
        )


# ==========================================
# 6. GET VALID ACCESS TOKEN
# ==========================================

async def get_valid_access_token(db: Session):

    connection = get_connection(db)

    if not connection.access_token:
        raise HTTPException(
            status_code=401,
            detail="Spotify is not connected. Connect your account first."
        )

    now = datetime.now(timezone.utc)
    expires_at = connection.expires_at

    if expires_at is None:
        return await refresh_spotify_token(connection, db)

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now + timedelta(seconds=60):
        return await refresh_spotify_token(connection, db)

    return connection.access_token


# ==========================================
# 7. SPOTIFY CONNECTION STATUS
# ==========================================

@router.get("/status")
def spotify_status(db: Session = Depends(get_db)):

    connection = (
        db.query(SpotifyConnection)
        .filter(SpotifyConnection.id == 1)
        .first()
    )

    if not connection or not connection.access_token:
        return {"connected": False, "profile": None}

    return {
        "connected": True,
        "profile": {
            "id": connection.spotify_user_id,
            "display_name": connection.display_name,
            "email": connection.email,
            "country": connection.country,
            "product": connection.product,
        }
    }


# ==========================================
# 8. GET SPOTIFY PROFILE
# ==========================================

@router.get("/profile")
async def spotify_profile(db: Session = Depends(get_db)):

    access_token = await get_valid_access_token(db)

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                PROFILE_URL,
                headers={"Authorization": f"Bearer {access_token}"},
            )

        if response.status_code == 401:
            raise HTTPException(
                status_code=401,
                detail="Spotify authorization expired. Please reconnect."
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail="Could not retrieve Spotify profile."
            )

        profile = response.json()

        return {
            "id": profile.get("id"),
            "display_name": profile.get("display_name"),
            "email": profile.get("email"),
            "country": profile.get("country"),
            "product": profile.get("product"),
            "images": profile.get("images"),
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("Spotify profile error:", str(exc))

        raise HTTPException(
            status_code=502,
            detail="Spotify profile request failed."
        )


# ==========================================
# 9. GET SPOTIFY TOP TRACKS AND TOP ARTISTS
# ==========================================

async def fetch_spotify_top_items(
    item_type: str,
    time_range: str,
    limit: int,
    db: Session
):

    access_token = await get_valid_access_token(db)

    url = f"{TOP_ITEMS_URL}/{item_type}"
    params = {"time_range": time_range, "limit": limit}

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                url,
                params=params,
                headers={"Authorization": f"Bearer {access_token}"},
            )

        if response.status_code == 401:
            raise HTTPException(
                status_code=401,
                detail="Spotify authorization expired. Please reconnect."
            )

        if response.status_code == 403:
            raise HTTPException(
                status_code=403,
                detail=(
                    "Spotify denied access to top items. "
                    "Check your app access and user-top-read permission."
                )
            )

        if response.status_code == 429:
            raise HTTPException(
                status_code=429,
                detail="Spotify rate limit reached. Please try again later."
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=(
                    f"Spotify API request failed with status "
                    f"{response.status_code}."
                )
            )

        return response.json()

    except HTTPException:
        raise

    except Exception as exc:
        print("Spotify top items error:", str(exc))

        raise HTTPException(
            status_code=502,
            detail="Could not retrieve Spotify top items."
        )


# ==========================================
# 10. GET TOP TRACKS
# ==========================================

@router.get("/top-tracks")
async def get_spotify_top_tracks(
    time_range: str = "medium_term",
    limit: int = 10,
    db: Session = Depends(get_db)
):

    if time_range not in VALID_TIME_RANGES:
        raise HTTPException(status_code=400, detail="Invalid time_range.")

    if not 1 <= limit <= 50:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 50."
        )

    return await fetch_spotify_top_items(
        item_type="tracks",
        time_range=time_range,
        limit=limit,
        db=db,
    )


# ==========================================
# 11. GET TOP ARTISTS
# ==========================================

@router.get("/top-artists")
async def get_spotify_top_artists(
    time_range: str = "medium_term",
    limit: int = 10,
    db: Session = Depends(get_db)
):

    if time_range not in VALID_TIME_RANGES:
        raise HTTPException(status_code=400, detail="Invalid time_range.")

    if not 1 <= limit <= 50:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 50."
        )

    return await fetch_spotify_top_items(
        item_type="artists",
        time_range=time_range,
        limit=limit,
        db=db,
    )


# ==========================================
# 12. DISCONNECT SPOTIFY
# ==========================================

@router.delete("/disconnect")
def disconnect_spotify(db: Session = Depends(get_db)):

    connection = (
        db.query(SpotifyConnection)
        .filter(SpotifyConnection.id == 1)
        .first()
    )

    if connection:
        connection.spotify_user_id = None
        connection.display_name = None
        connection.email = None
        connection.country = None
        connection.product = None

        connection.access_token = None
        connection.refresh_token = None
        connection.token_type = None
        connection.scope = None
        connection.expires_at = None

        connection.pending_state = None

        db.commit()

    return {
        "message": "Spotify disconnected successfully.",
        "connected": False
    }


# ==========================================
# 13. DEBUG GRANTED SCOPES
# ==========================================

@router.get("/debug-scopes")
def debug_spotify_scopes(db: Session = Depends(get_db)):
    connection = get_connection(db)

    granted_scopes = (connection.scope or "").split()

    return {
        "granted_scopes": granted_scopes,
        "has_user_top_read": "user-top-read" in granted_scopes,
        "has_recently_played": "user-read-recently-played" in granted_scopes,
    }


# ==========================================
# 14. RECENTLY PLAYED (LIVE FROM SPOTIFY)
# ==========================================

async def fetch_recently_played(limit: int, db: Session) -> list:

    access_token = await get_valid_access_token(db)

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                RECENTLY_PLAYED_URL,
                params={"limit": limit},
                headers={"Authorization": f"Bearer {access_token}"},
            )
    except httpx.HTTPError as exc:
        print("Spotify recently played error:", str(exc))
        raise HTTPException(
            status_code=502,
            detail="Could not reach Spotify."
        )

    if response.status_code == 401:
        raise HTTPException(
            status_code=401,
            detail="Spotify authorization expired. Please reconnect."
        )

    if response.status_code == 403:
        raise HTTPException(
            status_code=403,
            detail=(
                "Spotify denied access to recently played. "
                "Reconnect to grant user-read-recently-played."
            )
        )

    if response.status_code == 429:
        raise HTTPException(
            status_code=429,
            detail="Spotify rate limit reached. Please try again later."
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Spotify API request failed with status {response.status_code}."
        )

    return response.json().get("items", [])


# ==========================================
# SYNC RECENTLY PLAYED FROM SPOTIFY TO DATABASE
# (used by the React "Sync Spotify" button, the frontend
#  auto-sync, and the background auto-sync loop)
# ==========================================

@router.post("/recently-played/sync")
async def sync_recently_played(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    if not 1 <= limit <= 50:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 50"
        )

    # Only one sync at a time
    async with _sync_lock:

        access_token = await get_valid_access_token(db)

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.get(
                    RECENTLY_PLAYED_URL,
                    params={"limit": limit},
                    headers={
                        "Authorization": f"Bearer {access_token}"
                    }
                )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Spotify API error: {response.text}"
                )

            spotify_data = response.json()
            spotify_items = spotify_data.get("items", [])
            saved_count = 0

            for item in spotify_items:
                track = item.get("track") or {}
                track_id = track.get("id")
                played_at = item.get("played_at")

                if not track_id or not played_at:
                    continue

                # Check whether this exact play is already saved.
                existing = db.query(SpotifyPlayHistory).filter(
                    SpotifyPlayHistory.spotify_track_id == track_id,
                    SpotifyPlayHistory.played_at == played_at
                ).first()

                if existing:
                    continue

                artists = ", ".join(
                    artist.get("name", "")
                    for artist in track.get("artists", [])
                    if artist.get("name")
                )

                album = track.get("album") or {}
                images = album.get("images") or []
                context = item.get("context") or {}
                external_urls = track.get("external_urls") or {}

                history_record = SpotifyPlayHistory(
                    spotify_track_id=track_id,
                    track_name=track.get("name") or "Unknown",
                    artist_names=artists,
                    album_name=album.get("name"),
                    artwork_url=(
                        images[0].get("url") if images else None
                    ),
                    spotify_url=external_urls.get("spotify"),
                    played_at=played_at,
                    context_type=context.get("type"),
                    context_uri=context.get("uri")
                )

                db.add(history_record)
                saved_count += 1

            db.commit()

            return {
                "message": "Recently played songs synced successfully",
                "fetched_from_spotify": len(spotify_items),
                "new_records_saved": saved_count
            }

        except HTTPException:
            db.rollback()
            raise

        except Exception as error:
            db.rollback()
            print("Recently played sync error:", str(error))

            raise HTTPException(
                status_code=500,
                detail="Could not sync Spotify listening history"
            )


# ==========================================
# GET RECENTLY PLAYED FROM POSTGRESQL
# ==========================================

@router.get("/recently-played")
def get_recently_played_from_database(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    if not 1 <= limit <= 50:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 50"
        )

    records = (
        db.query(SpotifyPlayHistory)
        .order_by(
            SpotifyPlayHistory.played_at.desc(),
            SpotifyPlayHistory.id.desc()
        )
        .limit(limit)
        .all()
    )

    return {
        "total": len(records),
        "items": [
            {
                "id": record.id,
                "spotify_track_id": record.spotify_track_id,
                "track_name": record.track_name,
                "artist_names": record.artist_names,
                "album_name": record.album_name,
                "artwork_url": record.artwork_url,
                "spotify_url": record.spotify_url,
                "played_at": record.played_at,
                "context_type": record.context_type
            }
            for record in records
        ]
    }


# ==========================================
# 15. SYNC RECENTLY PLAYED INTO POSTGRESQL
# (alternate route - function renamed so it no longer
#  overwrites sync_recently_played above)
# ==========================================

@router.post("/sync-recently-played")
async def sync_recently_played_alt(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    if not 1 <= limit <= 50:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 50."
        )

    async with _sync_lock:

        items = await fetch_recently_played(limit, db)

        inserted = 0
        skipped = 0

        try:
            for item in items:
                track = item.get("track") or {}
                track_id = track.get("id")
                played_at = item.get("played_at")

                # Local files and podcasts can have no track id
                if not track_id or not played_at:
                    skipped += 1
                    continue

                already_saved = (
                    db.query(SpotifyPlayHistory.id)
                    .filter(
                        SpotifyPlayHistory.spotify_track_id == track_id,
                        SpotifyPlayHistory.played_at == played_at,
                    )
                    .first()
                )

                if already_saved:
                    skipped += 1
                    continue

                album = track.get("album") or {}
                images = album.get("images") or []
                artists = track.get("artists") or []
                context = item.get("context") or {}

                db.add(
                    SpotifyPlayHistory(
                        spotify_track_id=track_id,
                        track_name=track.get("name") or "Unknown track",
                        artist_names=", ".join(
                            a.get("name", "") for a in artists if a.get("name")
                        ),
                        album_name=album.get("name"),
                        artwork_url=images[0].get("url") if images else None,
                        spotify_url=(track.get("external_urls") or {}).get("spotify"),
                        played_at=played_at,
                        context_type=context.get("type"),
                        context_uri=context.get("uri"),
                    )
                )
                inserted += 1

            db.commit()

        except Exception as exc:
            db.rollback()
            print("Spotify sync error:", str(exc))
            raise HTTPException(
                status_code=500,
                detail="Could not save play history."
            )

        return {
            "fetched": len(items),
            "inserted": inserted,
            "skipped": skipped,
        }


# ==========================================
# 16. READ SAVED PLAY HISTORY
# ==========================================

@router.get("/history")
def get_play_history(
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    if not 1 <= limit <= 200:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 200."
        )

    if offset < 0:
        raise HTTPException(
            status_code=400,
            detail="Offset cannot be negative."
        )

    rows = (
        db.query(SpotifyPlayHistory)
        .order_by(SpotifyPlayHistory.played_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "total": len(rows),
        "items": [
            {
                "id": r.id,
                "spotify_track_id": r.spotify_track_id,
                "track_name": r.track_name,
                "artist_names": r.artist_names,
                "album_name": r.album_name,
                "artwork_url": r.artwork_url,
                "spotify_url": r.spotify_url,
                "played_at": r.played_at,
                "context_type": r.context_type,
                "context_uri": r.context_uri,
            }
            for r in rows
        ],
    }


# ==========================================
# 17. AUTOMATIC SPOTIFY LISTENING HISTORY SYNC
# (background task - start it from main.py, see lifespan example)
# ==========================================

async def spotify_auto_sync_loop():

    print("Spotify automatic sync service started.")

    while True:
        db_generator = get_db()
        db = None

        try:
            db = next(db_generator)

            # Check whether Spotify is connected
            connection = (
                db.query(SpotifyConnection)
                .filter(SpotifyConnection.id == 1)
                .first()
            )

            if connection and connection.access_token:

                # Reuse the existing sync route logic
                result = await sync_recently_played(
                    limit=50,
                    db=db
                )

                if result["new_records_saved"] > 0:
                    print(
                        f"Spotify auto-sync: "
                        f"{result['new_records_saved']} new songs saved."
                    )

            else:
                print("Spotify auto-sync: account not connected.")

        except HTTPException as error:
            print("Spotify auto-sync:", error.detail)

        except Exception as error:
            print("Spotify background sync error:", str(error))

        finally:
            if db is not None:
                db.close()

            db_generator.close()

        # Check again after 60 seconds
        await asyncio.sleep(AUTO_SYNC_INTERVAL_SECONDS)