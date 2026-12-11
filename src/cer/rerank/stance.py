"""Stance-aware LLM reranker over the top 30. Implements AM1.

Hard rule 1: the prompt contains only the claim and the document text, never the narrative.
Ordering: tier 0 = contradicts/qualifies, tier 1 = irrelevant, tier 2 = supports; within a
tier by score desc, then first-stage order. Supports therefore sit below every
contradicts/qualifies document. Positions beyond `depth` keep first-stage order below.
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

from cer import config
from cer.llm.client import complete

STANCES = {"contradicts", "qualifies", "supports", "irrelevant"}
TIER = {"contradicts": 0, "qualifies": 0, "irrelevant": 1, "supports": 2}
MAX_WORDS = 400


def build_prompt(claim: str, document: str, version: str = "v1") -> str:
    template = (config.ROOT / "prompts" / f"stance_{version}.txt").read_text(encoding="utf-8")
    doc = " ".join(document.split()[:MAX_WORDS])
    return template.replace("{claim}", claim).replace("{document}", doc)


def parse(output: str) -> dict:
    """Parse model JSON. Unparseable output is recorded as rationale='parse_error'."""
    try:
        text = re.sub(r"^```(?:json)?|```$", "", output.strip(), flags=re.M).strip()
        obj = json.loads(text)
        stance = str(obj["stance"]).lower()
        if stance not in STANCES:
            raise ValueError(stance)
        score = min(1.0, max(0.0, float(obj["score"])))
        return {"stance": stance, "score": score, "rationale": str(obj.get("rationale", ""))}
    except (ValueError, KeyError, TypeError):
        return {"stance": "irrelevant", "score": 0.0, "rationale": "parse_error"}


def score_doc(claim: str, document: str) -> dict:
    llm = config.load("llm")
    version = llm["prompt_versions"]["stance"]
    out = complete(build_prompt(claim, document, version), model=llm["model"],
                   prompt_version=f"stance_{version}", temperature=llm["temperature"],
                   max_tokens=llm["max_tokens"])
    return parse(out)


def rerank(claim: str, ranking: list[str], doc_text: Callable[[str], str],
           scorer: Callable[[str, str], dict] = score_doc, depth: int = 30,
           workers: int = 16) -> list[str]:
    head, tail = ranking[:depth], ranking[depth:]
    with ThreadPoolExecutor(workers) as ex:
        judged = list(zip(head, ex.map(lambda d: scorer(claim, doc_text(d)), head)))
    order = sorted(range(len(judged)),
                   key=lambda i: (TIER[judged[i][1]["stance"]], -judged[i][1]["score"], i))
    return [judged[i][0] for i in order] + tail
