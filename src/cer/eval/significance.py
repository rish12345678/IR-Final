"""Paired two-sided randomization (sign-flip) test over claims."""
from __future__ import annotations

import numpy as np


def paired_randomization(a, b, n_resamples: int = 10000, seed: int = 4220) -> dict:
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    if len(d) == 0:
        return {"mean_diff": float("nan"), "p": float("nan"), "n": 0}
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_resamples, len(d)))
    null = np.abs((signs * d).mean(axis=1))
    observed = abs(d.mean())
    p = (np.sum(null >= observed - 1e-12) + 1) / (n_resamples + 1)
    return {"mean_diff": float(d.mean()), "p": float(p), "n": int(len(d))}
