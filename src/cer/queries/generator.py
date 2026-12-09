"""LLM counter-query generator, 4 styles. Implements B6 / BP4.

Hard rule 1: this module may only ever see the claim text, never the narrative.
Prompts live in prompts/<style>_v<N>.txt and contain {claim} and {k} placeholders.
Outputs are cached to cache/queries/<style>_<version>/<claim_id>.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from cer import config
from cer.llm.client import complete

STYLES = ["negation", "boundary", "alt_explanation", "failed_replication"]
PROMPT_DIR = config.ROOT / "prompts"
QUERY_CACHE = config.ROOT / "cache" / "queries"


def build_prompt(style: str, claim: str, version: str = "v1", k: int = 3) -> str:
    template = (PROMPT_DIR / f"{style}_{version}.txt").read_text(encoding="utf-8")
    return template.replace("{claim}", claim).replace("{k}", str(k))


def parse_queries(output: str, k: int) -> list[str]:
    text = re.sub(r"^```(?:json)?|```$", "", output.strip(), flags=re.M).strip()
    items = json.loads(text)
    if not isinstance(items, list):
        raise ValueError("expected a JSON list of queries")
    queries = [str(q).strip() for q in items if str(q).strip()]
    if not queries:
        raise ValueError("model returned no queries")
    return queries[:k]


def generate(style: str, claim_id: str, claim: str) -> list[str]:
    """Return K counter-queries for one style (file cache, then LLM cache, then API)."""
    llm = config.load("llm")
    version, k = llm["prompt_versions"][style], llm["queries_per_style"]
    path = QUERY_CACHE / f"{style}_{version}" / f"{claim_id}.json"
    if path.exists():
        return json.loads(path.read_text())["queries"]
    out = complete(build_prompt(style, claim, version, k), model=llm["model"],
                   prompt_version=f"{style}_{version}", temperature=llm["temperature"],
                   max_tokens=llm["max_tokens"])
    queries = parse_queries(out, k)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"claim_id": claim_id, "style": style, "model": llm["model"],
                                "queries": queries}, indent=2))
    return queries
