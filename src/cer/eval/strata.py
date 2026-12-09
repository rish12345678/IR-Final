"""Per-stratum aggregation (A1): split per-claim metrics by claim-sheet columns."""
from __future__ import annotations

import pandas as pd


def stratify(per_claim: pd.DataFrame, claims: list[dict], by: str) -> pd.DataFrame:
    """Mean of every metric per value of `by` (tag or contestedness), plus claim count `n`."""
    group = pd.Series({c["id"]: c[by] for c in claims}, name=by)
    joined = per_claim.join(group, how="inner")
    out = joined.groupby(by).mean(numeric_only=True)
    out["n"] = joined.groupby(by).size()
    return out
