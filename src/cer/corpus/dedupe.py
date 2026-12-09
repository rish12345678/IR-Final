"""Near-duplicate removal: normalized-title match, then MinHash LSH on text."""
from __future__ import annotations

import re

from datasketch import MinHash, MinHashLSH


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def _minhash(text: str, num_perm: int = 128) -> MinHash:
    m = MinHash(num_perm=num_perm)
    words = _norm(text).split()
    for i in range(max(1, len(words) - 2)):  # 3-word shingles
        m.update(" ".join(words[i:i + 3]).encode())
    return m


def dedupe(docs: list[dict], threshold: float = 0.9) -> list[dict]:
    """Keep the first of each duplicate group; order of `docs` decides."""
    seen_titles: set[str] = set()
    lsh = MinHashLSH(threshold=threshold, num_perm=128)
    kept = []
    for d in docs:
        title = _norm(d.get("title", ""))
        if title and title in seen_titles:
            continue
        mh = _minhash(d["text"])
        if lsh.query(mh):
            continue
        lsh.insert(d["docid"], mh)
        if title:
            seen_titles.add(title)
        kept.append(d)
    return kept
