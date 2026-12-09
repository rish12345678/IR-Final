"""Inter-annotator agreement (BP2). Compares raw/<a> and raw/<b> on shared (qid, docid) pairs."""
from __future__ import annotations

from sklearn.metrics import cohen_kappa_score, confusion_matrix

LABELS = [0, 1, 2, 3]


def agreement(a: dict[tuple[str, str], int], b: dict[tuple[str, str], int]) -> dict:
    keys = sorted(set(a) & set(b))
    x, y = [a[k] for k in keys], [b[k] for k in keys]
    if not keys:
        raise ValueError("annotators share no judged pairs")
    return {
        "n_pairs": len(keys),
        "kappa": float(cohen_kappa_score(x, y, labels=LABELS)),
        "kappa_quadratic": float(cohen_kappa_score(x, y, labels=LABELS, weights="quadratic")),
        "kappa_binary": float(cohen_kappa_score([int(v >= 2) for v in x], [int(v >= 2) for v in y])),
        "confusion": confusion_matrix(x, y, labels=LABELS).tolist(),  # rows = A, cols = B
    }
