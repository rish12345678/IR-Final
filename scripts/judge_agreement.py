"""Label reliability without extra LLM calls (replaces human double-annotation kappa, BP2).

Compares the guided LLM judge (claim + narrative + document) with the stance reranker's cached
verdicts (claim + document, no narrative) on every pair both labeled. Stance maps to labels:
contradicts=3, qualifies=2, supports=1, irrelevant=0. Same model family, different inputs and prompts,
so this measures judge stability AND quantifies judge/reranker overlap (a circularity check).
Runs fully offline from the committed cache.
Output: results/table_7_judge_vs_reranker_agreement.{csv,md}, results/table_8_judge_vs_reranker_confusion.{csv,md}
"""
import argparse
import json
import sys

import pandas as pd

from cer import claims as claims_mod
from cer import config
from cer.corpus.io import load_corpus
from cer.eval.agreement import LABELS, agreement
from cer.eval.report import write_table
from cer.judge.llm_judge import load_labels
from cer.llm.client import CACHE_DIR, _key
from cer.rerank.stance import build_prompt, parse

STANCE_TO_LABEL = {"contradicts": 3, "qualifies": 2, "supports": 1, "irrelevant": 0}


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    llm = config.load("llm")
    claims = {c["id"]: c for c in claims_mod.load()}
    text = {d["docid"]: f"{d.get('title', '')}. {d['text']}" for d in load_corpus()}
    judge = load_labels()
    stance = {}
    for (qid, docid) in judge:
        path = CACHE_DIR / "stance_v1" / f"{_key(llm['model'], 'stance_v1', build_prompt(claims[qid]['claim'], text[docid]))}.json"
        if path.exists():
            v = parse(json.loads(path.read_text())["output"])
            if v["rationale"] != "parse_error":
                stance[(qid, docid)] = STANCE_TO_LABEL[v["stance"]]
    ag = agreement(judge, stance)
    rows = [{"statistic": k, "value": v} for k, v in ag.items() if k != "confusion"]
    rows.append({"statistic": "n_claims", "value": len({q for q, _ in stance})})
    write_table(pd.DataFrame(rows).set_index("statistic"), 7, "judge_vs_reranker_agreement", config.RESULTS)
    conf = pd.DataFrame(ag["confusion"], index=[f"judge={l}" for l in LABELS],
                        columns=[f"reranker={l}" for l in LABELS])
    write_table(conf, 8, "judge_vs_reranker_confusion", config.RESULTS)
    print({k: v for k, v in ag.items() if k != "confusion"})
    print(conf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
