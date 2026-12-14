"""Build every report table from runs + qrels (B7, BP3, BP5, AM2, A1). All outputs go to results/.

Tables: 1 all runs, 2 ndcg robustness gains, 3 strata by tag, 4 strata by contestedness,
5 reformulation vs reranker gain per stratum, 6 significance, 7 inter-annotator agreement.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from cer.eval import metrics
from cer.eval.agreement import agreement
from cer.eval.report import write_table
from cer.eval.significance import paired_randomization
from cer.eval.strata import stratify
from cer.qrels import Qrels, load_annotations
from cer.runs import read_run

PRIMARY = "bm25"


def load_runs(runs_dir: Path) -> dict[str, dict]:
    return {p.stem: read_run(p) for p in sorted(Path(runs_dir).glob("*.txt"))}


def build_tables(runs_dir: Path, qrels: Qrels, claims: list[dict], out_dir: Path,
                 raw_dir: Path | None = None, raw_names: tuple[str, str] = ("sid", "rishab")) -> None:
    runs = load_runs(runs_dir)
    if not runs:
        raise RuntimeError(f"no run files in {runs_dir}")
    if not qrels:
        raise RuntimeError("empty qrels: annotation must be adjudicated before evaluation")
    per = {n: metrics.evaluate_run(r, qrels) for n, r in runs.items()}
    per_alt = {n: metrics.evaluate_run(r, qrels, metrics.ALT_GAINS) for n, r in runs.items()}

    t1 = pd.DataFrame({n: d.mean() for n, d in per.items()}).T
    t1.index.name = "run"
    write_table(t1, 1, "all_runs", out_dir)
    bm = t1[t1.index.str.startswith(f"{PRIMARY}__")]
    (out_dir / "best_system.txt").write_text(bm["ndcg@10"].idxmax() + "\n")  # used by A2 and error analysis
    low = t1[t1["judged@10"] < 0.9]
    for name in low.index:
        print(f"WARNING: {name} Judged@10={t1.loc[name, 'judged@10']:.3f} < 0.9", file=sys.stderr)

    t2 = pd.DataFrame({n: {"ndcg@10_alt_gains": d["ndcg@10"].mean()} for n, d in per_alt.items()}).T
    t2.index.name = "run"
    write_table(t2, 2, "ndcg_alt_gains", out_dir)

    primary = [n for n in runs if n.startswith(f"{PRIMARY}__")]
    for num, slug, col in ((3, "strata_tag", "tag"), (4, "strata_contestedness", "contestedness")):
        frames = []
        for n in primary:
            s = stratify(per[n], claims, col)
            s.insert(0, "run", n)
            frames.append(s.reset_index())
        if frames:
            write_table(pd.concat(frames).set_index([col, "run"]), num, slug, out_dir)

    def gain(col, ndcg_of, base, alt):
        if base not in per or alt not in per:
            return float("nan")
        return (stratify(per[alt], claims, col)["ndcg@10"] - stratify(per[base], claims, col)["ndcg@10"])

    delta_rows = []
    for col in ("tag", "contestedness"):
        refo = gain(col, None, f"{PRIMARY}__claim__none__none", f"{PRIMARY}__all4__rrf__none")
        rerk = gain(col, None, f"{PRIMARY}__all4__rrf__none", f"{PRIMARY}__all4__rrf__stance")
        if isinstance(refo, pd.Series) and isinstance(rerk, pd.Series):
            for level in refo.index:
                delta_rows.append({"stratum": f"{col}={level}", "reformulation_gain": refo[level],
                                   "reranker_gain": rerk[level]})
    write_table(pd.DataFrame(delta_rows).set_index("stratum") if delta_rows else
                pd.DataFrame(columns=["reformulation_gain", "reranker_gain"]), 5, "gain_by_stratum", out_dir)

    pairs = []
    for main in (f"{PRIMARY}__all4__rrf__none", f"{PRIMARY}__all4__rrf__stance"):
        for base in (f"{PRIMARY}__claim__none__none", f"{PRIMARY}__negation__none__none"):
            pairs.append((main, base))
    for n in primary:
        if n.endswith("__none"):
            pairs.append((n[:-len("none")] + "stance", n))
    rows = []
    for a, b in pairs:
        if a in per and b in per:
            for metric in ("ndcg@10", "map"):
                r = paired_randomization(per[a][metric], per[b][metric].reindex(per[a].index))
                rows.append({"system": a, "versus": b, "metric": metric, **r})
    write_table(pd.DataFrame(rows).set_index("system") if rows else pd.DataFrame(), 6, "significance", out_dir)

    if raw_dir and all((raw_dir / n).exists() for n in raw_names):
        a, b = (load_annotations(raw_dir / n) for n in raw_names)
        if set(a) & set(b):
            ag = agreement(a, b)
            rows = [{"statistic": k, "value": v} for k, v in ag.items() if k != "confusion"]
            for i, row in enumerate(ag["confusion"]):
                rows.append({"statistic": f"confusion_row_{i}_(A={i})", "value": str(row)})
            write_table(pd.DataFrame(rows).set_index("statistic"), 7, "agreement", out_dir)
