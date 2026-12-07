"""Baseline query builders. Implements B4 (claim) and B5 (naive negation).

B5 is intentionally naive and uses no LLM: it exists to show surface negation fails.
"""
from __future__ import annotations

import re

_AUX = r"\b(is|are|was|were|does|do|did|can|could|will|would|has|have|had|should|may|might)\b"


def raw_claim(claim: str) -> str:
    return claim.strip()


def naive_negation(claim: str) -> str:
    text = claim.strip().rstrip(".")
    m = re.search(_AUX, text)
    if m:
        return f"{text[:m.end()]} not{text[m.end():]}"
    return f"no evidence that {text}"
