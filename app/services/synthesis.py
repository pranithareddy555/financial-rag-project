def build_response(answer_text: str, context_blocks: list[dict], method: str) -> dict:
    citations = []
    for block in context_blocks:
        metadata = block.get("metadata", {})
        citations.append(
            {
                "source_file": metadata.get("source_file"),
                "page_numbers": metadata.get("page_numbers", []),
                "chunk_id": metadata.get("chunk_id"),
                "preview": block.get("text", "")[:220],
            }
        )

    return {"answer": answer_text, "citations": citations, "method": method}
