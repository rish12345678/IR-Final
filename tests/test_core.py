import csv

from cer import claims
from cer.fusion.rrf import rrf
from cer.queries.baselines import naive_negation
from cer.queries.generator import STYLES, build_prompt

NARRATIVE = ("Claim restated: x. Contradicts (3): a. Qualifies (2): b. "
             "Supports (1): c. Irrelevant (0): d.")


def _row(**over):
    row = {"id": "H01", "domain": "health", "source": "author", "source_note": "n",
           "claim": "Coffee is bad.", "tag": "direct", "contestedness": "high",
           "narrative": NARRATIVE, "seed queries": "coffee health|coffee risk"}
    row.update(over)
    return row


def test_validator_accepts_good_row():
    assert claims.validate([_row()]) == []


def test_validator_catches_problems():
    errs = claims.validate([
        _row(), _row(),                       # duplicate id
        _row(id="H02", tag="maybe"),          # bad enum
        _row(id="H03", claim="No period"),    # no period
        _row(id="H04", narrative="Contradicts (3): a."),
        _row(id="H05", **{"seed queries": " | "}),
    ])
    joined = "\n".join(errs)
    for needle in ["duplicate", "tag=", "period", "narrative missing", "empty seed"]:
        assert needle in joined


def test_load_requires_exact_columns(tmp_path):
    p = tmp_path / "c.tsv"
    with open(p, "w", newline="") as f:
        csv.writer(f, delimiter="\t").writerow(["id", "claim"])
    try:
        claims.load(p)
    except claims.ClaimSheetError:
        return
    raise AssertionError("expected ClaimSheetError")


def test_rrf_orders_by_combined_rank():
    fused = rrf([["a", "b", "c"], ["b", "a", "d"]], k=60)
    assert [d for d, _ in fused][:2] == ["a", "b"]
    assert {d for d, _ in fused} == {"a", "b", "c", "d"}


def test_naive_negation():
    assert naive_negation("Coffee is harmful.") == "Coffee is not harmful"
    assert naive_negation("Coffee harms sleep.").startswith("no evidence that")


def test_prompts_never_contain_narrative():
    """Hard rule 1: generator prompts get the claim only."""
    for style in STYLES:
        prompt = build_prompt(style, "Coffee is bad.")
        assert "Coffee is bad." in prompt
        assert "Contradicts (3)" not in prompt and "Claim restated" not in prompt
