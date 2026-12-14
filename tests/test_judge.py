import pandas as pd

from cer.judge import llm_judge
from cer.summaries import a2

NARR = "Claim restated: x. Contradicts (3): a. Qualifies (2): b. Supports (1): c. Irrelevant (0): d."


def test_guided_judge_sees_narrative_noguide_does_not():
    guided = llm_judge.build_prompt("Coffee is bad.", NARR, "T", "doc text")
    noguide = llm_judge.build_noguide_prompt("Coffee is bad.", "T", "doc text")
    assert "Contradicts (3): a." in guided and "Coffee is bad." in guided
    assert "Claim restated" not in noguide and "Coffee is bad." in noguide


def test_judge_parse():
    assert llm_judge.parse('```json\n{"label": 2, "rationale": "r"}\n```') == 2
    assert llm_judge.parse('{"label": 5}') is None
    assert llm_judge.parse("nope") is None


def test_label_roundtrip(tmp_path):
    labels = {("H01", "d1"): 3, ("H01", "d2"): 0, ("E01", "d3"): 1}
    llm_judge.write_labels(labels, tmp_path)
    assert llm_judge.load_labels(tmp_path) == labels


def test_a2_score_parse_and_agreement():
    assert a2.parse_scores('{"contradicting_finding": 2, "relevant_caveat": 1, "no_unsupported_claim": 2}') == {
        "contradicting_finding": 2, "relevant_caveat": 1, "no_unsupported_claim": 2}
    assert a2.parse_scores('{"contradicting_finding": 3, "relevant_caveat": 1, "no_unsupported_claim": 2}') is None
    rows = [{"packet_id": f"P{i}", "scorer": s, "qid": "H01", "contradicting_finding": i % 3,
             "relevant_caveat": (i + 1) % 3, "no_unsupported_claim": 2} for i in range(6) for s in ("scorer_a", "scorer_b")]
    ag = a2.scorer_agreement(pd.DataFrame(rows))
    assert ag["exact_agreement"] == 1.0 and ag["n_ratings"] == 18
