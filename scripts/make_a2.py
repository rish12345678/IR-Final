"""A2 blind summary evaluation: build packets, or analyze scores.

  make_a2.py --system hybrid__all4__rrf__stance     # generate summaries, packets, key
  make_a2.py --analyze results/a2_scores.csv        # join scores to key (open the key only now)

Outputs: results/a2_packets.json (blind), results/a2_key.json (do not open before scoring),
results/a2_score_sheet.csv (one row per packet per scorer, rubric columns empty).
Scores CSV columns: packet_id, scorer, qid, contradicting_finding, relevant_caveat, no_unsupported_claim.
"""
import argparse
import csv
import json
import sys

import pandas as pd

from cer import claims as claims_mod
from cer import config
from cer.corpus.io import load_corpus
from cer.llm.client import complete
from cer.runs import read_run
from cer.summaries import a2

BASELINE = "bm25__claim__none__none"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--system", help="run name of the best system (top-5 used)")
    ap.add_argument("--analyze", help="CSV of teammate scores")
    ap.add_argument("--scorers", nargs=2, default=["sid", "rishab"])
    args = ap.parse_args()
    key_path = config.RESULTS / "a2_key.json"

    if args.analyze:
        res = a2.analyze(pd.read_csv(args.analyze), json.loads(key_path.read_text()))
        (config.RESULTS / "a2_analysis.json").write_text(json.dumps(res, indent=2))
        print(json.dumps(res, indent=2))
        return 0
    if not args.system:
        ap.error("--system or --analyze required")

    llm = config.load("llm")
    version = llm["prompt_versions"]["summarizer"]
    claims = {c["id"]: c for c in claims_mod.load()}
    text = {d["docid"]: f"{d.get('title', '')}. {d['text']}" for d in load_corpus()}
    runs = {"standard": read_run(config.RUNS / f"{BASELINE}.txt"),
            "counter_evidence": read_run(config.RUNS / f"{args.system}.txt")}
    items = []
    for qid in a2.select_claims(list(claims.values())):
        for system, run in runs.items():
            prompt = a2.summary_prompt(claims[qid]["claim"], [text[d] for d in run[qid][:5]], version)
            summary = complete(prompt, model=llm["model"], prompt_version=f"summarizer_{version}",
                               temperature=llm["temperature"], max_tokens=llm["max_tokens"])
            items.append({"qid": qid, "system": system, "summary": summary})
    packets, key = a2.make_packets(items)
    (config.RESULTS / "a2_packets.json").write_text(json.dumps(packets, indent=2))
    key_path.write_text(json.dumps(key, indent=2))
    with open(config.RESULTS / "a2_score_sheet.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["packet_id", "scorer", "qid", *a2.RUBRIC])
        for p in packets:
            for s in args.scorers:
                w.writerow([p["packet_id"], s, p["qid"], "", "", ""])
    print(f"{len(packets)} packets written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
