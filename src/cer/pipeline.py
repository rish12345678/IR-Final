"""Experiment matrix (AGENTS.md 5.5). Implements B4, B5, B6, BP5, AM2.

A retriever is any object with search(query, k) -> [(docid, score)].
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Callable

from cer.fusion.rrf import rrf
from cer.queries.baselines import naive_negation, raw_claim
from cer.queries.generator import STYLES, generate
from cer.rerank import stance
from cer.runs import Run, run_name

QUERY_METHODS = ["claim", "negation"] + [f"style_{s}" for s in STYLES] + ["all4"]
RERANKS = ["none", "stance"]


def matrix(retrievers: list[str]) -> list[tuple[str, str, str]]:
    """All (retriever, queries, rerank) cells."""
    return [(r, q, rr) for r in retrievers for q in QUERY_METHODS for rr in RERANKS]


def fusion_name(queries: str) -> str:
    return "none" if queries in {"claim", "negation"} else "rrf"


def subqueries(method: str, claim_id: str, claim: str,
               get_queries: Callable[[str, str, str], list[str]] = generate) -> list[str]:
    if method == "claim":
        return [raw_claim(claim)]
    if method == "negation":
        return [naive_negation(claim)]
    if method == "all4":
        return [q for s in STYLES for q in get_queries(s, claim_id, claim)]
    if method.startswith("style_"):
        return get_queries(method[len("style_"):], claim_id, claim)
    raise ValueError(method)


def first_stage(retriever, queries: list[str], depth: int = 100, rrf_k: int = 60) -> list[str]:
    rankings = [[d for d, _ in retriever.search(q, depth)] for q in queries]
    if len(rankings) == 1:
        return rankings[0][:depth]
    return [d for d, _ in rrf(rankings, k=rrf_k)][:depth]


def make_run(claims: list[dict], retriever, method: str, rerank: str,
             doc_text: Callable[[str], str], get_queries=generate,
             scorer=stance.score_doc, depth: int = 100, rrf_k: int = 60,
             rerank_depth: int = 30, claim_workers: int = 3) -> Run:
    def one(c: dict) -> tuple[str, list[str]]:
        ranking = first_stage(retriever, subqueries(method, c["id"], c["claim"], get_queries),
                              depth, rrf_k)
        if rerank == "stance":
            ranking = stance.rerank(c["claim"], ranking, doc_text, scorer, rerank_depth)
        return c["id"], ranking

    with ThreadPoolExecutor(claim_workers if rerank == "stance" else 1) as ex:
        return dict(ex.map(one, claims))


def name_for(retriever: str, method: str, rerank: str) -> str:
    return run_name(retriever, method, fusion_name(method), rerank)
