"""OpenAlex downloader for abstracts, preprints, and reports (B1).

Raw API responses are cached under data/corpus/raw/openalex/ (gitignored) so re-runs are free.
No contact email is sent; the User-Agent is generic.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import requests

API = "https://api.openalex.org/works"
RAW_DIR = Path(__file__).resolve().parents[3] / "data" / "corpus" / "raw" / "openalex"
MIN_WORDS = 40
# OpenAlex work type -> corpus source_type
SOURCE_TYPE = {"article": "abstract", "preprint": "abstract", "review": "abstract", "report": "report"}


def abstract_from_index(inv: dict | None) -> str:
    if not inv:
        return ""
    slots: dict[int, str] = {}
    for word, positions in inv.items():
        for p in positions:
            slots[p] = word
    return " ".join(slots[i] for i in sorted(slots))


def to_doc(work: dict) -> dict | None:
    text = abstract_from_index(work.get("abstract_inverted_index"))
    stype = SOURCE_TYPE.get(work.get("type"))
    if stype is None or len(text.split()) < MIN_WORDS or not work.get("title"):
        return None
    loc = work.get("primary_location") or {}
    return {"docid": "oa_" + work["id"].rsplit("/", 1)[-1], "source_type": stype,
            "title": work["title"], "text": text,
            "url": loc.get("landing_page_url") or work["id"], "year": work.get("publication_year")}


def fetch(query: str, work_type: str, n: int, raw_dir: Path = RAW_DIR, pause: float = 0.5) -> list[dict]:
    """Top-n relevance-ranked works of one type for one query (cached on disk)."""
    key = hashlib.sha256(f"{query}|{work_type}|{n}".encode()).hexdigest()[:20]
    path = raw_dir / f"{key}.json"
    if path.exists():
        results = json.loads(path.read_text())
    else:
        params = {"search": query, "filter": f"type:{work_type},has_abstract:true",
                  "per-page": min(n, 200),
                  "select": "id,title,type,publication_year,abstract_inverted_index,primary_location"}
        if os.environ.get("OPENALEX_API_KEY"):
            params["api_key"] = os.environ["OPENALEX_API_KEY"]  # never logged
        for attempt in range(8):  # back off on rate limits (429) and transient server errors
            resp = requests.get(API, params=params, headers={"User-Agent": "cer-course-project"}, timeout=60)
            if resp.status_code not in (429, 500, 502, 503, 504):
                break
            time.sleep(min(60, 2 ** attempt * 2) if pause else 0)
        if not resp.ok:  # do not use raise_for_status: its message includes the URL (and the key)
            raise RuntimeError(f"OpenAlex request failed with HTTP {resp.status_code} for query {query!r}")
        results = resp.json()["results"]
        raw_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(results))
        time.sleep(pause)
    return [d for d in map(to_doc, results) if d]


def gather(seed_queries: list[str], per_query: dict[str, int]) -> list[dict]:
    """per_query maps OpenAlex work type -> how many works to take per seed query."""
    docs: dict[str, dict] = {}
    for q in seed_queries:
        for wtype, n in per_query.items():
            for d in fetch(q, wtype, n):
                docs.setdefault(d["docid"], d)
    return list(docs.values())
