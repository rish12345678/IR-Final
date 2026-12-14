"""A2 blind summary evaluation (LLM scorers replace human scorers; disclose this in the report).

  make_a2.py --system bm25__all4__rrf__stance   # summaries -> blind packets + key + sources
  make_a2.py --score                            # two LLM scorers rate every packet (system name hidden)
  make_a2.py --analyze                          # join scores to the key AFTER scoring

Outputs in results/: a2_packets.json (blind), a2_key.json (read only by --analyze),
a2_sources.json (docs each summary saw, for scorers), a2_scores.csv, a2_analysis.json,
table_9_a2_summaries.{csv,md}.
"""
import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from cer import claims as claims_mod
from cer import config
from cer.corpus.io import load_corpus
from cer.eval.report import write_table
from cer.llm.client import complete
from cer.runs import read_run
from cer.summaries import a2

BASELINE = "bm25__claim__none__none"
R = config.RESULTS


def generate(system: str) -> None:
    llm = config.load("llm")
    version = llm["prompt_versions"]["summarizer"]
    claims = {c["id"]: c for c in claims_mod.load()}
    text = {d["docid"]: f"{d.get('title', '')}. {d['text']}" for d in load_corpus()}
    runs = {"standard": read_run(config.RUNS / f"{BASELINE}.txt"),
            "counter_evidence": read_run(config.RUNS / f"{system}.txt")}
    jobs = [(qid, s, runs[s][qid][:5]) for qid in a2.select_claims(list(claims.values())) for s in runs]

    def work(job):
        qid, s, docs = job
        prompt = a2.summary_prompt(claims[qid]["claim"], [text[d] for d in docs], version)
        out = complete(prompt, model=llm["model"], prompt_version=f"summarizer_{version}",
                       temperature=llm["temperature"], max_tokens=llm["max_tokens"])
        return {"qid": qid, "system": s, "summary": out, "sources": [text[d] for d in docs]}

    with ThreadPoolExecutor(8) as ex:
        items = list(ex.map(work, jobs))
    packets, key = a2.make_packets([{k: i[k] for k in ("qid", "system", "summary")} for i in items])
    sources = {}
    for p in packets:  # attach sources by (qid, summary) so scorers can check unsupported claims
        match = next(i for i in items if i["qid"] == p["qid"] and i["summary"] == p["summary"])
        sources[p["packet_id"]] = match["sources"]
    (R / "a2_packets.json").write_text(json.dumps(packets, indent=2))
    (R / "a2_key.json").write_text(json.dumps(key, indent=2))
    (R / "a2_sources.json").write_text(json.dumps(sources, indent=2))
    print(f"{len(packets)} blind packets written")


def score() -> None:
    llm = config.load("llm")
    claims = {c["id"]: c for c in claims_mod.load()}
    packets = json.loads((R / "a2_packets.json").read_text())
    sources = json.loads((R / "a2_sources.json").read_text())

    def work(job):
        scorer, p = job
        prompt = a2.score_prompt(scorer, claims[p["qid"]]["claim"], claims[p["qid"]]["narrative"],
                                 p["summary"], sources[p["packet_id"]])
        out = complete(prompt, model=llm["model"], prompt_version=a2.SCORERS[scorer], temperature=0.0,
                       max_tokens=llm["max_tokens"])
        return scorer, p, a2.parse_scores(out)

    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(work, [(s, p) for p in packets for s in a2.SCORERS]))
    with open(R / "a2_scores.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["packet_id", "scorer", "qid", *a2.RUBRIC])
        for scorer, p, sc in results:
            if sc:
                w.writerow([p["packet_id"], scorer, p["qid"], *(sc[k] for k in a2.RUBRIC)])
    print(f"{sum(1 for _, _, s in results if s)}/{len(results)} ratings parsed")


def analyze() -> None:
    res = a2.analyze(pd.read_csv(R / "a2_scores.csv"), json.loads((R / "a2_key.json").read_text()))
    (R / "a2_analysis.json").write_text(json.dumps(res, indent=2))
    rows = [{"system": s, "mean_total_score_0_to_6": res["means"][s],
             **{k: res[f"mean_{k}"][s] for k in a2.RUBRIC}} for s in sorted(res["means"])]
    write_table(pd.DataFrame(rows).set_index("system"), 9, "a2_summaries", R)
    print(json.dumps(res, indent=2))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--system", help="run name of the best system (top-5 used)")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()
    if args.system:
        generate(args.system)
    if args.score:
        score()
    if args.analyze:
        analyze()
    if not (args.system or args.score or args.analyze):
        ap.error("choose --system, --score and/or --analyze")
    return 0


if __name__ == "__main__":
    sys.exit(main())
