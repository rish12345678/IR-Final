"""A2: blind summary evaluation tooling (AGENTS.md 6.5).

Flow: select_claims -> summary_prompt (same prompt/model/cap for both systems) ->
make_packets (shuffled, random ids, key kept separately) -> teammates score the sheet ->
analyze (joins scores to the key AFTER scoring).
"""
from __future__ import annotations

import json
import random
import re
from collections import defaultdict

import pandas as pd

from cer import config
from cer.eval.significance import paired_randomization
from sklearn.metrics import cohen_kappa_score

RUBRIC = ["contradicting_finding", "relevant_caveat", "no_unsupported_claim"]  # 0-2 each


def select_claims(claims: list[dict], n: int = 15, seed: int = 4220) -> list[str]:
    """Round-robin over (domain, tag) cells so domains and strata stay balanced."""
    cells: dict[tuple[str, str], list[str]] = defaultdict(list)
    for c in sorted(claims, key=lambda c: c["id"]):
        cells[(c["domain"], c["tag"])].append(c["id"])
    rng = random.Random(seed)
    for ids in cells.values():
        rng.shuffle(ids)
    keys = sorted(cells)
    chosen: list[str] = []
    while len(chosen) < n and any(cells.values()):
        for k in keys:
            if cells[k] and len(chosen) < n:
                chosen.append(cells[k].pop())
    return sorted(chosen)


def summary_prompt(claim: str, doc_texts: list[str], version: str = "v1") -> str:
    template = (config.ROOT / "prompts" / f"summarizer_{version}.txt").read_text()
    docs = "\n\n".join(f"[{i}] {t}" for i, t in enumerate(doc_texts, start=1))
    return template.replace("{claim}", claim).replace("{documents}", docs)


def make_packets(items: list[dict], seed: int = 4220) -> tuple[list[dict], dict]:
    """items: {qid, system, summary}. Returns (packets without system names, key)."""
    rng = random.Random(seed)
    shuffled = list(items)
    rng.shuffle(shuffled)
    ids = rng.sample(range(10000, 100000), len(shuffled))
    packets, key = [], {}
    for pid, it in zip(ids, shuffled):
        packets.append({"packet_id": f"P{pid}", "qid": it["qid"], "summary": it["summary"]})
        key[f"P{pid}"] = it["system"]
    return packets, key


def analyze(scores: pd.DataFrame, key: dict) -> dict:
    """scores columns: packet_id, scorer, qid + RUBRIC. Returns per-system means and paired test."""
    scores = scores.copy()
    scores["total"] = scores[RUBRIC].sum(axis=1)
    scores["system"] = scores["packet_id"].map(key)
    per_claim = scores.groupby(["qid", "system"])["total"].mean().unstack("system").dropna()
    systems = sorted(per_claim.columns)
    out = {"means": per_claim.mean().to_dict(), "n_claims": len(per_claim)}
    for item in RUBRIC:  # per-rubric-item means by system
        out[f"mean_{item}"] = scores.groupby("system")[item].mean().to_dict()
    if {"scorer_a", "scorer_b"} <= set(scores["scorer"]):
        out["scorer_agreement"] = scorer_agreement(scores)
    if len(systems) == 2:
        a, b = systems
        out["paired"] = {"a": a, "b": b, **paired_randomization(per_claim[a], per_claim[b])}
    return out


SCORERS = {"scorer_a": "a2_score_a_v1", "scorer_b": "a2_score_b_v1"}  # two independent LLM scorer prompts


def score_prompt(scorer: str, claim: str, narrative: str, summary: str, sources: list[str]) -> str:
    """Scorers see the claim, its narrative, the source docs and the summary, never the system name."""
    template = (config.ROOT / "prompts" / f"{SCORERS[scorer]}.txt").read_text()
    src = "\n\n".join(f"[{i}] {' '.join(t.split()[:150])}" for i, t in enumerate(sources, start=1))
    return (template.replace("{claim}", claim).replace("{narrative}", narrative)
            .replace("{sources}", src).replace("{summary}", summary))


def parse_scores(output: str) -> dict | None:
    try:
        obj = json.loads(re.sub(r"^```(?:json)?|```$", "", output.strip(), flags=re.M).strip())
        scores = {k: int(obj[k]) for k in RUBRIC}
        return scores if all(0 <= v <= 2 for v in scores.values()) else None
    except (ValueError, KeyError, TypeError):
        return None


def scorer_agreement(scores: pd.DataFrame) -> dict:
    """Quadratic-weighted kappa between the two scorers over all (packet, rubric item) ratings."""
    a = scores[scores.scorer == "scorer_a"].set_index("packet_id")[RUBRIC]
    b = scores[scores.scorer == "scorer_b"].set_index("packet_id")[RUBRIC].reindex(a.index)
    x, y = a.to_numpy().ravel(), b.to_numpy().ravel()
    out = {"n_ratings": int(len(x)), "exact_agreement": float((x == y).mean()),
           "kappa_quadratic": float(cohen_kappa_score(x, y, labels=[0, 1, 2], weights="quadratic"))}
    for item in RUBRIC:
        out[f"kappa_{item}"] = float(cohen_kappa_score(a[item], b[item], labels=[0, 1, 2], weights="quadratic"))
    return out
