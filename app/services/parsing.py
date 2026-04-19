from pathlib import Path
import fitz


def parse_document(file_path: Path) -> list[dict]:
    suffix = file_path.suffix.lower()
    if suffix == ".txt":
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        return [{"page_number": 1, "text": text}]

    if suffix != ".pdf":
        raise ValueError(f"Unsupported file type: {suffix}")

    doc = fitz.open(file_path)
    pages: list[dict] = []
    for i, page in enumerate(doc, start=1):
        pages.append({"page_number": i, "text": page.get_text("text")})
    return pages
