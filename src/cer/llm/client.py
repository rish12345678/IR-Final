"""Single cached LLM wrapper (hard rule 5). All LLM calls go through here.

Cache key: sha256(model, prompt_version, input). Each entry records model and
temperature. Set CER_OFFLINE=1 to read from cache only (a miss raises).
API key comes from ANTHROPIC_API_KEY (never stored in the repo).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parents[3] / "cache" / "llm"


class CacheMiss(RuntimeError):
    pass


def _key(model: str, prompt_version: str, text: str) -> str:
    return hashlib.sha256(json.dumps([model, prompt_version, text]).encode()).hexdigest()


def complete(text: str, *, model: str, prompt_version: str, temperature: float = 0.0,
             max_tokens: int = 1024, offline: bool | None = None) -> str:
    offline = os.environ.get("CER_OFFLINE") == "1" if offline is None else offline
    path = CACHE_DIR / prompt_version / f"{_key(model, prompt_version, text)}.json"
    if path.exists():
        return json.loads(path.read_text())["output"]
    if offline:
        raise CacheMiss(f"offline mode and no cache entry for {path.name}")
    import anthropic  # lazy: not needed for offline runs

    resp = anthropic.Anthropic().messages.create(
        model=model, max_tokens=max_tokens, temperature=temperature,
        messages=[{"role": "user", "content": text}],
    )
    output = resp.content[0].text
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"model": model, "temperature": temperature,
                                "prompt_version": prompt_version,
                                "input": text, "output": output}, indent=2))
    return output
