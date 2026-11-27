
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    func
)

from app.database import Base


# ==========================================
# MEMORY MODEL - EXISTING
# ==========================================

class Memory(Base):
    __tablename__ = "memories"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(100), default="general")
    artist = Column(String(255), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )


# ==========================================
# CHAT MESSAGE MODEL - EXISTING
# ==========================================

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_message = Column(Text, nullable=False)
    ai_response = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


# ==========================================
# SONG MODEL - ADDITIONAL
# ==========================================

class Song(Base):
    __tablename__ = "songs"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(255), nullable=False, index=True)
    artist = Column(String(255), nullable=True)
    album = Column(String(255), nullable=True)

    artwork_url = Column(Text, nullable=True)
    spotify_url = Column(Text, nullable=True)

    source = Column(
        String(50),
        default="manual",
        nullable=False
    )

    status = Column(
        String(30),
        default="discovered",
        nullable=False,
        index=True
    )

    is_wishlisted = Column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

# ==========================================
# SPOTIFY CONNECTION MODEL - NEW
# ==========================================

class SpotifyConnection(Base):
    __tablename__ = "spotify_connections"

    id = Column(Integer, primary_key=True, default=1)

    spotify_user_id = Column(String(255), nullable=True)
    display_name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    country = Column(String(20), nullable=True)
    product = Column(String(50), nullable=True)

    access_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    token_type = Column(String(50), nullable=True)
    scope = Column(Text, nullable=True)

    expires_at = Column(DateTime(timezone=True), nullable=True)

    pending_state = Column(String(255), nullable=True)

    connected_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

class SpotifyPlayHistory(Base):
    __tablename__ = "spotify_play_history"

    id = Column(Integer, primary_key=True, index=True)

    spotify_track_id = Column(String(100), nullable=False, index=True)
    track_name = Column(String(500), nullable=False)
    artist_names = Column(Text, nullable=True)
    album_name = Column(String(500), nullable=True)

    artwork_url = Column(Text, nullable=True)
    spotify_url = Column(Text, nullable=True)

    played_at = Column(String(100), nullable=False, index=True)

    context_type = Column(String(100), nullable=True)
    context_uri = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )
