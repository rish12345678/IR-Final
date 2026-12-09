"""Config and path helpers. Reads configs/*.yaml."""
from __future__ import annotations

from pathlib import Path

import os

import yaml

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RUNS = ROOT / "runs"
RESULTS = ROOT / "results"
INDEXES = ROOT / "indexes"


def load_env(path: Path = ROOT / ".env") -> None:
    """Load KEY=VALUE lines from .env into os.environ (existing variables win)."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.removeprefix("export ").partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


load_env()


def load(name: str) -> dict:
    cfg = yaml.safe_load((ROOT / "configs" / f"{name}.yaml").read_text())
    if name == "llm" and os.environ.get("GEMINI_MODEL"):
        cfg["model"] = os.environ["GEMINI_MODEL"]  # .env overrides the yaml default
    return cfg
