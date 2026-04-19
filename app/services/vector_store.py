import chromadb
from app.config import settings

_client = chromadb.PersistentClient(path=settings.chroma_dir)
_collection = _client.get_or_create_collection(name=settings.collection_name, metadata={"hnsw:space": "cosine"})


def get_collection():
    return _collection


def upsert_chunks(ids: list[str], documents: list[str], metadatas: list[dict], embeddings: list[list[float]]) -> None:
    if not ids:
        return
    _collection.upsert(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)
