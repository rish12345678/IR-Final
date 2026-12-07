"""LLM counter-query generator, 4 styles. Implements B6 / BP4.

Hard rule 1: this module may only ever see the claim text, never the narrative.
Prompts live in prompts/<style>_v<N>.txt and contain a single {claim} placeholder.
"""
from __future__ import annotations

from pathlib import Path

STYLES = ["negation", "boundary", "alt_explanation", "failed_replication"]
PROMPT_DIR = Path(__file__).resolve().parents[3] / "prompts"


def build_prompt(style: str, claim: str, version: str = "v1", k: int = 3) -> str:
    template = (PROMPT_DIR / f"{style}_{version}.txt").read_text(encoding="utf-8")
    return template.replace("{claim}", claim).replace("{k}", str(k))


def generate(style: str, claim_id: str, claim: str, **kwargs) -> list[str]:
    """Return K counter-queries for one style (cached via cer.llm.client)."""
    raise NotImplementedError("wire up cer.llm.client.complete and cache/queries/<version>/<claim_id>.json")
