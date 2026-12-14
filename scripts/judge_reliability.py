"""Judge reliability check (replaces the human double-annotation kappa, BP2).

Re-labels every judged pair of 15 balanced claims with a narrative-free judge (claim + document only)
and compares to the guided judge (claim + narrative + document): Cohen's kappa (4-label, quadratic,
binary relevant/non-relevant) and the confusion matrix.
Output: data/llm_labels_noguide/<qid>.tsv, results/table_7_judge_agreement.{csv,md},
results/table_8_judge_confusion.{csv,md}.
"""
import argparse
import random
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from cer import claims as claims_mod
from cer import config
from cer.corpus.io import load_corpus
from cer.eval.agreement import LABELS, agreement
from cer.eval.report import write_table
from cer.judge.llm_judge import NOGUIDE_DIR, judge_noguide, load_labels, write_labels
from cer.summaries.a2 import select_claims


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--max-pairs", type=int, default=150, help="seeded sample size (contract overlap: 150 pairs)")
    args = ap.parse_args()
    claims = {c["id"]: c for c in claims_mod.load()}
    subset = set(select_claims(list(claims.values()), 15))
    corpus = {d["docid"]: d for d in load_corpus()}
    guided = {k: v for k, v in load_labels().items() if k[0] in subset}
    keys = sorted(guided)
    random.Random(4220).shuffle(keys)
    guided = {k: guided[k] for k in sorted(keys[:args.max_pairs])}
    second = load_labels(NOGUIDE_DIR)
    todo = [k for k in guided if k not in second]
    print(f"{len(subset)} claims, {len(guided)} pairs, {len(todo)} to re-judge", flush=True)
    with ThreadPoolExecutor(args.workers) as ex:
        for k, label in zip(todo, ex.map(lambda k: judge_noguide(claims[k[0]], corpus[k[1]]), todo)):
            if label is not None:
                second[k] = label
    write_labels(second, NOGUIDE_DIR)
    ag = agreement(guided, {k: v for k, v in second.items() if k in guided})
    rows = [{"statistic": k, "value": v} for k, v in ag.items() if k != "confusion"]
    write_table(pd.DataFrame(rows).set_index("statistic"), 7, "judge_agreement", config.RESULTS)
    conf = pd.DataFrame(ag["confusion"], index=[f"guided={l}" for l in LABELS],
                        columns=[f"noguide={l}" for l in LABELS])
    write_table(conf, 8, "judge_confusion", config.RESULTS)
    print({k: v for k, v in ag.items() if k != "confusion"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
