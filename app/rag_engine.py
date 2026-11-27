
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from app.models import Memory


# ==========================================
# CHROMADB CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

CHROMA_PATH = BASE_DIR / "chroma_db"

CHROMA_PATH.mkdir(
    parents=True,
    exist_ok=True
)

chroma_client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)


# Create or connect to collection
collection = chroma_client.get_or_create_collection(
    name="melodymind_memories",
    metadata={
        "hnsw:space": "cosine"
    }
)


# ==========================================
# EMBEDDING MODEL
# ==========================================

print("Loading Sentence Transformer model...")

embedding_model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

print("Embedding model loaded successfully!")


# ==========================================
# INDEX POSTGRESQL MEMORIES
# ==========================================

def index_all_memories(db):

    """
    Read memories from PostgreSQL
    and store their embeddings in ChromaDB.
    """

    memories = db.query(Memory).all()

    if not memories:
        return 0

    ids = []
    documents = []
    metadatas = []

    for memory in memories:

        memory_text = (
            f"Title: {memory.title or ''}\n"
            f"Content: {memory.content or ''}\n"
            f"Category: {memory.category or ''}\n"
            f"Artist: {memory.artist or ''}"
        )

        ids.append(str(memory.id))

        documents.append(memory_text)

        metadatas.append({
            "memory_id": str(memory.id),
            "title": str(memory.title or ""),
            "category": str(memory.category or ""),
            "artist": str(memory.artist or "")
        })


    # Convert memories into embeddings
    embeddings = embedding_model.encode(
        documents,
        convert_to_numpy=True
    ).tolist()


    # Insert new records or update existing records
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(ids)


# ==========================================
# RETRIEVE RELEVANT MEMORIES
# ==========================================

def retrieve_relevant_memories(question, limit=3):

    """
    Search ChromaDB for memories
    relevant to the user's question.
    """

    if not question or not question.strip():
        return []

    total_memories = collection.count()

    if total_memories == 0:
        return []


    # Convert user's question into an embedding
    question_embedding = embedding_model.encode(
        question.strip(),
        convert_to_numpy=True
    ).tolist()


    # Search ChromaDB
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=min(limit, total_memories)
    )


    documents = results.get("documents", [[]])

    if not documents or not documents[0]:
        return []


    return documents[0]

# ==========================================
# FIND SIMILAR EXISTING MEMORY
# ==========================================


def find_similar_memory(
    title,
    content,
    category,
    artist=None,
    threshold=0.40
):

    if not content or not content.strip():
        return None

    # Search only within the same category
    category_records = collection.get(
        where={"category": category},
        include=["metadatas"]
    )

    total_records = len(category_records["ids"])

    if total_records == 0:
        return None

    # Prepare text in the same format used during indexing
    memory_text = (
        f"Title: {title or ''}\n"
        f"Content: {content or ''}\n"
        f"Category: {category or ''}\n"
        f"Artist: {artist or ''}"
    )

    # Generate embedding
    embedding = embedding_model.encode(
        memory_text,
        convert_to_numpy=True
    ).tolist()

    # Search multiple memories in the same category
    results = collection.query(
        query_embeddings=[embedding],
        n_results=min(5, total_records),
        where={"category": category}
    )

    if not results["ids"] or not results["ids"][0]:
        return None

    # Find the closest matching memory
    for index, distance in enumerate(results["distances"][0]):

        if distance <= threshold:

            return {
                "id": results["ids"][0][index],
                "content": results["documents"][0][index],
                "distance": distance
            }

    return None

def rebuild_chroma_index(db):
    """
    Rebuild ChromaDB using the current PostgreSQL records.

    This removes stale vector records and recreates
    the index from the latest PostgreSQL data.
    """

    # Get all existing ChromaDB IDs
    existing_records = collection.get()

    existing_ids = existing_records.get("ids", [])

    # Delete old vector records
    if existing_ids:
        collection.delete(ids=existing_ids)

    # Re-index all PostgreSQL memories
    total_indexed = index_all_memories(db)

    return {
        "deleted_old_vectors": len(existing_ids),
        "indexed_memories": total_indexed,
        "status": "success"
    }
