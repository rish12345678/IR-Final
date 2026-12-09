"""Passage chunking: ~200-300 words with overlap. Chunk ids are <parent>#p<n>."""
from __future__ import annotations


def chunk_words(text: str, target: int = 250, overlap: int = 40) -> list[str]:
    words = text.split()
    if len(words) <= target:
        return [text.strip()]
    step = target - overlap
    chunks = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + target]))
        if start + target >= len(words):
            break
    return chunks


def chunk_doc(doc: dict, target: int = 250, overlap: int = 40) -> list[dict]:
    pieces = chunk_words(doc["text"], target, overlap)
    if len(pieces) == 1:
        return [doc]
    return [{**doc, "docid": f"{doc['docid']}#p{i}", "text": p} for i, p in enumerate(pieces)]
