"""Single cached LLM wrapper (hard rule 5). All LLM calls go through here.

Cache key: sha256(model, prompt_version, input). Each entry records model and
temperature. Set CER_OFFLINE=1 to read from cache only (a miss raises).
API key comes from GEMINI_API_KEY (never stored in the repo).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from cer import config  # noqa: F401  (loads .env)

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
    from google import genai  # lazy: not needed for offline runs
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    output, last_err, budget = None, None, max_tokens
    for attempt in range(8):  # retry rate limits, transient errors, empty or truncated output; never cache failures
        try:
            resp = client.models.generate_content(
                model=model, contents=text,
                config=types.GenerateContentConfig(temperature=temperature, max_output_tokens=budget),
            )
            finish = str(getattr(resp.candidates[0], "finish_reason", "")) if resp.candidates else ""
            if "MAX_TOKENS" in finish:  # hidden thinking used the budget: retry with double, never cache truncation
                last_err = RuntimeError(f"output truncated (MAX_TOKENS) at {budget} tokens")
                budget = min(budget * 2, 65536)
                continue
            if resp.text:
                output = resp.text
                break
            last_err = RuntimeError("empty response")
        except Exception as e:  # noqa: BLE001  (SDK raises several error types)
            last_err = e
        time.sleep(min(30, 2 ** attempt))
    if output is None:
        raise RuntimeError(f"LLM call failed after retries: {type(last_err).__name__}: {str(last_err)[:200]}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"model": model, "temperature": temperature,
                                "prompt_version": prompt_version,
                                "input": text, "output": output}, indent=2))
    return output
