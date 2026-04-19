from __future__ import annotations

import re
from collections import Counter
from typing import List, Tuple

import ollama

from app.config import settings


STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "for", "on", "with", "by", "is", "are", "was", "were",
    "this", "that", "these", "those", "it", "as", "at", "be", "from", "into", "about", "what", "which",
    "who", "whom", "how", "why", "when", "where", "summarize", "document", "please", "give", "me"
}


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r'(?<=[.!?])\s+', text)
    return [p.strip() for p in parts if p.strip()]


def _keywords(question: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9%$.-]+", question.lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def _score_sentence(sentence: str, keywords: set[str]) -> Tuple[int, int]:
    words = re.findall(r"[a-zA-Z0-9%$.-]+", sentence.lower())
    counts = Counter(words)
    score = sum(counts.get(k, 0) for k in keywords)
    has_number = 1 if re.search(r"\d", sentence) else 0
    return score, has_number


def _extractive_answer(question: str, context_chunks: List[str]) -> str:
    keywords = _keywords(question)
    sentences: list[tuple[tuple[int, int], str]] = []
    for chunk in context_chunks:
        for sent in _split_sentences(chunk):
            if len(sent) < 40:
                continue
            sentences.append((_score_sentence(sent, keywords), sent))

    sentences.sort(key=lambda x: (x[0][0], x[0][1], len(x[1])), reverse=True)
    top = []
    seen = set()
    for _, sent in sentences:
        normalized = sent.lower()
        if normalized in seen:
            continue
        seen.add(normalized)
        top.append(sent)
        if len(top) == 4:
            break

    if not top:
        joined = " ".join(context_chunks)[:1200].strip()
        return joined or "No answer could be generated from the indexed document."

    return "\n\n".join(top)


def generate_answer(question: str, context_chunks: List[str]) -> tuple[str, str]:
    if not context_chunks:
        return "No relevant context found.", "none"

    if settings.use_ollama:
        try:
            context = "\n\n".join(context_chunks)
            prompt = f"""
You are a financial document assistant.
Answer ONLY from the provided context.
Do not invent facts.
If the answer is not present, say: Not found in document.
Keep the answer concise and clear.

Context:
{context}

Question:
{question}

Answer:
"""
            response = ollama.chat(
                model=settings.ollama_model,
                messages=[{"role": "user", "content": prompt}],
            )
            return response["message"]["content"].strip(), f"ollama:{settings.ollama_model}"
        except Exception:
            pass

    return _extractive_answer(question, context_chunks), "extractive-fallback"
