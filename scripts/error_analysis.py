"""Error analysis of the best system (AM3).

Failure types: (a) a relevant (label 2/3) document the system ranks below 20 (or not at all),
(b) a label-1 (supports) document in the top 3.
Step 1: sample candidates ->  analysis/error_candidates.tsv  (seeded, balanced across both types)
Step 2: bins assigned by reading the candidates are stored in analysis/error_bins.json
        ({"<qid>|<docid>": {"bin": "...", "note": "..."}}); --render writes analysis/errors.md.

  error_analysis.py --system auto --n 30
  error_analysis.py --system auto --render
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter

from cer import claims as claims_mod
from cer import config
from cer.corpus.io import load_corpus
from cer.qrels import read_qrels
from cer.runs import read_run

A = config.ROOT / "analysis"


def candidates(system: str, n: int, seed: int = 4220):
    qrels = read_qrels(config.DATA / "qrels" / "qrels.txt")
    run = read_run(config.RUNS / f"{system}.txt")
    missed, trapped = [], []
    for qid, q in sorted(qrels.items()):
        ranked = run.get(qid, [])
        pos = {d: i for i, d in enumerate(ranked, start=1)}
        for d, label in sorted(q.items()):
            rank = pos.get(d, 0)
            if label >= 2 and (rank == 0 or rank > 20):
                missed.append((qid, d, rank, label, "relevant doc ranked below 20"))
            if label == 1 and 0 < rank <= 3:
                trapped.append((qid, d, rank, label, "supports doc in top 3"))
    rng = random.Random(seed)
    rng.shuffle(missed)
    rng.shuffle(trapped)
    take_t = min(len(trapped), n // 2)
    chosen = trapped[:take_t] + missed[:n - take_t]
    return chosen, len(missed), len(trapped)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--system", default="auto")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    system = (config.RESULTS / "best_system.txt").read_text().strip() if args.system == "auto" else args.system
    chosen, n_missed, n_trap = candidates(system, args.n)
    claims = {c["id"]: c for c in claims_mod.load()}
    corpus = {d["docid"]: d for d in load_corpus()}
    A.mkdir(exist_ok=True)
    if not args.render:
        with open(A / "error_candidates.tsv", "w", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["qid", "docid", "rank", "label", "failure_type", "claim", "title", "text"])
            for qid, d, rank, label, kind in chosen:
                w.writerow([qid, d, rank or "unranked", label, kind, claims[qid]["claim"],
                            corpus[d].get("title", ""), " ".join(corpus[d]["text"].split()[:120])])
        print(f"{system}: {n_missed} missed-relevant and {n_trap} top-3 supports cases; wrote {len(chosen)} candidates")
        return 0
    bins = json.loads((A / "error_bins.json").read_text())
    counts = Counter(b["bin"] for b in bins.values())
    lines = [f"# Error analysis (AM3)\n", f"Best system: `{system}`. Labels are LLM-judged. Cases and bins were "
             f"reviewed by the coding assistant, not by a human annotator.\n",
             f"Population: {n_missed} relevant documents ranked below 20, {n_trap} supports documents in the top 3. "
             f"Sampled {len(chosen)} (seed 4220).\n", "## Bins\n"]
    lines += [f"- **{b}**: {c}" for b, c in counts.most_common()]
    lines.append("\n## Cases\n")
    for qid, d, rank, label, kind in chosen:
        b = bins.get(f"{qid}|{d}", {"bin": "unbinned", "note": ""})
        lines += [f"### {qid} / {d}", f"- Claim: {claims[qid]['claim']}",
                  f"- Document: {corpus[d].get('title', '')}", f"- Rank: {rank or 'unranked'}; label: {label}; type: {kind}",
                  f"- Bin: **{b['bin']}**. {b['note']}\n"]
    (A / "errors.md").write_text("\n".join(lines))
    print("wrote analysis/errors.md;", dict(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
