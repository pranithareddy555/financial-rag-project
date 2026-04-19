from app.services.embeddings import embed_texts
from app.services.vector_store import get_collection


def retrieve_context(question: str, top_k: int) -> list[dict]:
    collection = get_collection()
    query_embedding = embed_texts([question])[0]
    results = collection.query(query_embeddings=[query_embedding], n_results=top_k)

    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    ids = results.get("ids", [[]])[0]

    context_blocks: list[dict] = []
    for doc, meta, chunk_id in zip(docs, metas, ids):
        context_blocks.append(
            {
                "text": doc,
                "metadata": {
                    "source_file": (meta or {}).get("source_file"),
                    "page_numbers": (meta or {}).get("page_numbers", []),
                    "chunk_id": chunk_id,
                },
            }
        )
    return context_blocks
