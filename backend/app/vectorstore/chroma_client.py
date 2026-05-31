import chromadb
from chromadb.utils import embedding_functions
from app.config import get_settings

settings = get_settings()

_chroma_client: chromadb.PersistentClient = None

# Uses chromadb's built-in ONNX embedding model (all-MiniLM-L6-v2 via onnxruntime)
# No PyTorch required — ~50 MB download on first use
_embedding_fn = embedding_functions.DefaultEmbeddingFunction()


def get_chroma_client() -> chromadb.PersistentClient:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
        )
    return _chroma_client


def get_or_create_collection(project_id: str) -> chromadb.Collection:
    client = get_chroma_client()
    collection_name = f"project_{project_id}"
    return client.get_or_create_collection(
        name=collection_name,
        embedding_function=_embedding_fn,
        metadata={"hnsw:space": "cosine"},
    )


def clear_collection(project_id: str):
    client = get_chroma_client()
    collection_name = f"project_{project_id}"
    try:
        client.delete_collection(name=collection_name)
    except Exception:
        pass


def upsert_documents(project_id: str, documents: list[dict]):
    """
    documents: list of {id, content, source, source_type, source_url}
    """
    if not documents:
        return
    collection = get_or_create_collection(project_id)
    collection.upsert(
        ids=[d["id"] for d in documents],
        documents=[d["content"][:2000] for d in documents],  # truncate for embedding
        metadatas=[
            {
                "source": d.get("source", ""),
                "source_type": d.get("source_type", ""),
                "source_url": d.get("source_url", ""),
            }
            for d in documents
        ],
    )


def query_collection(project_id: str, query: str, n_results: int = 8) -> list[dict]:
    collection = get_or_create_collection(project_id)
    count = collection.count()
    if count == 0:
        return []
    results = collection.query(
        query_texts=[query],
        n_results=min(n_results, count),
        include=["documents", "metadatas", "distances"],
    )
    items = []
    if not results["ids"] or not results["ids"][0]:
        return items
    for doc, meta, dist in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        items.append({
            "content": doc,
            "source": meta.get("source", ""),
            "source_type": meta.get("source_type", ""),
            "source_url": meta.get("source_url", ""),
            "score": 1 - dist,  # cosine similarity
        })
    return items
