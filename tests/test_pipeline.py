import hashlib
import inspect
import json
import math

import numpy as np
import pandas as pd
import pytest

from cer import pipeline, qrels as qrels_mod, runs as runs_mod
from cer.corpus import chunk, dedupe, io as corpus_io
from cer.eval import agreement, metrics, significance, strata, tables
from cer.index.bm25 import BM25Index
from cer.index.dense import DenseIndex
from cer.index.hybrid import HybridIndex
from cer.pooling import pool
from cer.queries import generator
from cer.rerank import stance
from cer.summaries import a2

DOCS = [
    {"docid": "d1", "source_type": "abstract", "title": "Coffee and heart disease", "text": "coffee drinking was not associated with heart disease in a large cohort"},
    {"docid": "d2", "source_type": "abstract", "title": "Coffee boosts risk", "text": "coffee increases risk of heart disease in some patients"},
    {"docid": "d3", "source_type": "news", "title": "Stock markets", "text": "equities rallied as inflation cooled and interest rates fell"},
    {"docid": "d4", "source_type": "report", "title": "Solar panels", "text": "photovoltaic efficiency has improved steadily in the last decade"},
]


def fake_encoder(texts):
    vecs = []
    for t in texts:
        v = np.zeros(64)
        for w in t.lower().split():
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1
        vecs.append(v)
    return np.array(vecs)


# ---- indexes ----
def test_bm25_search_and_roundtrip(tmp_path):
    idx = BM25Index().build(DOCS)
    top = idx.search("coffee heart disease", 3)
    assert {d for d, _ in top[:2]} == {"d1", "d2"}
    idx.save(tmp_path)
    assert BM25Index.load(tmp_path).search("coffee heart disease", 3)[0][0] == top[0][0]
    assert idx.search("the of and", 3) == []  # all stopwords


def test_dense_and_hybrid(tmp_path):
    dense = DenseIndex(fake_encoder).build(DOCS)
    assert dense.search("solar photovoltaic efficiency", 1)[0][0] == "d4"
    dense.save(tmp_path)
    assert DenseIndex.load(tmp_path, fake_encoder).search("stock equities rallied", 1)[0][0] == "d3"
    hybrid = HybridIndex(BM25Index().build(DOCS), dense)
    assert len(hybrid.search("coffee heart", 3)) == 3


# ---- metrics ----
Q = {"a": 3, "b": 2, "c": 1, "d": 0}


def test_metrics_hand_computed():
    ranked = ["c", "a", "x", "b"]
    dcg = 2 / math.log2(3) + 1 / math.log2(5)
    ideal = 2 / math.log2(2) + 1 / math.log2(3)
    assert metrics.ndcg_at_k(ranked, Q) == pytest.approx(dcg / ideal)
    assert metrics.average_precision(ranked, Q) == pytest.approx((1 / 2 + 2 / 4) / 2)
    assert metrics.recall_at_k(ranked, Q, 2) == 0.5
    assert metrics.trap_at_k(ranked, Q) == 0.1
    assert metrics.relevant_at_k(ranked, Q) == 0.2
    assert metrics.judged_at_k(ranked, Q) == 0.3
    assert metrics.ndcg_at_k(["a", "b"], Q, gains=metrics.ALT_GAINS) == 1.0
    assert metrics.ndcg_at_k(["a"], {"a": 1}) == 0.0  # no relevant docs


def test_agreement_and_significance():
    a = {("q", str(i)): v for i, v in enumerate([3, 2, 1, 0, 2, 3])}
    b = {("q", str(i)): v for i, v in enumerate([3, 1, 1, 0, 2, 2])}
    r = agreement.agreement(a, b)
    assert r["n_pairs"] == 6 and r["confusion"][2][1] == 1 and -1 <= r["kappa"] <= 1
    assert agreement.agreement(a, a)["kappa"] == 1.0
    sig = significance.paired_randomization([1, 1, 1, 1, 1, 1, 1, 1], [0] * 8)
    assert sig["p"] < 0.05 and sig["mean_diff"] == 1.0
    assert significance.paired_randomization([1, 0], [0, 1])["p"] > 0.5


# ---- corpus utils ----
def test_chunk_dedupe_manifest(tmp_path):
    long = {"docid": "pm_1", "source_type": "abstract", "title": "t", "text": " ".join(f"w{i}" for i in range(600))}
    chunks = chunk.chunk_doc(long, 250, 40)
    assert chunks[0]["docid"] == "pm_1#p0" and len(chunks) == 3
    assert chunk.chunk_doc(DOCS[0]) == [DOCS[0]]
    copies = DOCS + [{**DOCS[0], "docid": "dup", "title": "Different"}, {**DOCS[1], "docid": "dup2", "title": "coffee boosts RISK!"}]
    assert [d["docid"] for d in dedupe.dedupe(copies)] == ["d1", "d2", "d3", "d4"]
    p, m = tmp_path / "c.jsonl", tmp_path / "m.json"
    corpus_io.write_corpus(DOCS, p)
    assert len(corpus_io.load_corpus(p)) == 4
    corpus_io.write_manifest(p, m)
    corpus_io.verify_manifest(p, m)
    p.write_text(p.read_text() + "\n")
    with pytest.raises(RuntimeError):
        corpus_io.verify_manifest(p, m)


# ---- run / qrels IO, pooling ----
def test_run_and_qrels_io(tmp_path):
    run = {"q1": ["a", "b", "c"]}
    runs_mod.write_run(tmp_path / "r.txt", run, "x")
    assert runs_mod.read_run(tmp_path / "r.txt") == run
    adj = tmp_path / "adj"
    adj.mkdir()
    (adj / "q1.tsv").write_text("qid\tdocid\tlabel\nq1\ta\t3\nq1\tb\t\n")
    n = qrels_mod.build_qrels(adj, tmp_path / "qrels.txt")
    assert n == 1 and qrels_mod.read_qrels(tmp_path / "qrels.txt") == {"q1": {"a": 3}}
    (adj / "bad.tsv").write_text("qid\tdocid\tlabel\nq1\tz\t7\n")
    with pytest.raises(ValueError):
        qrels_mod.load_annotations(adj)


def test_pool(tmp_path):
    runs = {"r1": {"q": ["a", "b", "c"]}, "r2": {"q": ["b", "d", "e"]}}
    p = pool.build_pool(runs, "q", 2)
    assert sorted(p) == ["a", "b", "d"] and p == pool.build_pool(runs, "q", 2)
    assert "a" not in pool.build_pool(runs, "q", 2, exclude={"a"})
    corpus = {d: {"title": d, "text": "t"} for d in "abcde"}
    pool.write_pool(tmp_path, "q", p, corpus)
    assert (tmp_path / "pool_q.jsonl").exists()
    assert "r1" not in (tmp_path / "pool_q.tsv").read_text()


# ---- generator, reranker, leakage ----
def test_generator_parse_and_cache(tmp_path, monkeypatch):
    assert generator.parse_queries('```json\n["a", "b", "c", "d"]\n```', 3) == ["a", "b", "c"]
    with pytest.raises(ValueError):
        generator.parse_queries("[]", 3)
    monkeypatch.setattr(generator, "QUERY_CACHE", tmp_path)
    calls = []
    monkeypatch.setattr(generator, "complete", lambda *a, **k: calls.append(a) or '["q1", "q2"]')
    assert generator.generate("negation", "H01", "Claim.") == ["q1", "q2"]
    assert generator.generate("negation", "H01", "Claim.") == ["q1", "q2"]
    assert len(calls) == 1  # second call served from file cache


def test_stance_parse_and_rerank():
    assert stance.parse('{"stance": "Qualifies", "score": 1.7, "rationale": "r"}')["score"] == 1.0
    assert stance.parse("garbage")["rationale"] == "parse_error"
    verdicts = {"s1": ("supports", 0.9), "c1": ("contradicts", 0.4), "q1": ("qualifies", 0.8),
                "i1": ("irrelevant", 0.1)}
    ranking = ["s1", "i1", "c1", "q1"] + [f"t{i}" for i in range(5)]
    scorer = lambda claim, doc: {"stance": verdicts[doc][0], "score": verdicts[doc][1], "rationale": ""}
    out = stance.rerank("claim", ranking, lambda d: d, scorer, depth=4)
    assert out[:4] == ["q1", "c1", "i1", "s1"] and out[4:] == ranking[4:]


def test_no_narrative_leakage():
    for fn in (generator.generate, generator.build_prompt, stance.rerank, stance.score_doc,
               stance.build_prompt, pipeline.make_run, pipeline.subqueries):
        assert "narrative" not in inspect.signature(fn).parameters
    prompt = stance.build_prompt("Coffee is bad.", "some document")
    assert "Contradicts (3)" not in prompt and "Claim restated" not in prompt


# ---- pipeline smoke on 2 claims ----
CLAIMS = [{"id": "H01", "claim": "Coffee increases heart disease risk.", "tag": "direct", "contestedness": "high", "domain": "health"},
          {"id": "E01", "claim": "Inflation lowers equities.", "tag": "nuance", "contestedness": "medium", "domain": "economics"}]
FAKE_QUERIES = lambda style, cid, claim: [f"{claim} {style}", f"{style} null effect"]


def test_pipeline_smoke_two_claims():
    bm25 = BM25Index().build(DOCS)
    text = {d["docid"]: d["text"] for d in DOCS}
    scorer = lambda c, d: {"stance": "supports" if "increases" in d else "qualifies", "score": 0.5, "rationale": ""}
    for method in pipeline.QUERY_METHODS:
        for rerank in pipeline.RERANKS:
            run = pipeline.make_run(CLAIMS, bm25, method, rerank, text.__getitem__, FAKE_QUERIES, scorer)
            assert set(run) == {"H01", "E01"} and run["H01"]
    assert pipeline.name_for("hybrid", "all4", "stance") == "hybrid__all4__rrf__stance"
    assert pipeline.name_for("bm25", "claim", "none") == "bm25__claim__none__none"
    assert len(pipeline.matrix(["bm25", "dense", "hybrid"])) == 3 * 7 * 2


# ---- tables end to end ----
def test_build_tables(tmp_path):
    runs_dir, out = tmp_path / "runs", tmp_path / "out"
    names = ["claim__none__none", "negation__none__none", "all4__rrf__none", "all4__rrf__stance"]
    base = ["a", "b", "c", "d"]
    for i, n in enumerate(names):
        r = {"H01": base[i % 4:] + base[:i % 4], "E01": list(reversed(base))}
        runs_mod.write_run(runs_dir / f"bm25__{n}.txt", r, n)
    q = {"H01": {"a": 3, "b": 2, "c": 1, "d": 0}, "E01": {"a": 0, "b": 1, "c": 2, "d": 3}}
    raw = tmp_path / "raw"
    for who, labels in (("sid", "3,2"), ("rishab", "3,1")):
        (raw / who).mkdir(parents=True)
        (raw / who / "x.tsv").write_text("qid\tdocid\tlabel\n" + "".join(
            f"H01\t{d}\t{l}\n" for d, l in zip("ab", labels.split(","))))
    tables.build_tables(runs_dir, q, CLAIMS, out, raw_dir=raw)
    produced = {p.name for p in out.glob("*")}
    for stem in ("table_1_all_runs", "table_3_strata_tag", "table_5_gain_by_stratum",
                 "table_6_significance", "table_7_agreement"):
        assert f"{stem}.csv" in produced and f"{stem}.md" in produced
    t1 = pd.read_csv(out / "table_1_all_runs.csv", index_col=0)
    assert {"ndcg@10", "map", "recall@20", "trap@10", "relevant@10", "judged@10"} <= set(t1.columns)
    with pytest.raises(RuntimeError):
        tables.build_tables(runs_dir, {}, CLAIMS, out)


def test_strata():
    per = pd.DataFrame({"ndcg@10": [1.0, 0.0]}, index=pd.Index(["H01", "E01"], name="qid"))
    s = strata.stratify(per, CLAIMS, "tag")
    assert s.loc["direct", "ndcg@10"] == 1.0 and s.loc["nuance", "n"] == 1


# ---- A2 ----
def test_a2_blinding_and_analysis():
    claims = [{"id": f"{d}{i:02d}", "domain": dom, "tag": tag}
              for d, dom in zip("HETS", ["health", "economics", "technology", "science"])
              for i, tag in enumerate(["direct", "nuance", "direct", "nuance"], start=1)]
    chosen = a2.select_claims(claims, 15)
    assert len(chosen) == 15 and chosen == a2.select_claims(claims, 15)
    items = [{"qid": q, "system": s, "summary": f"{s} {q}"} for q in chosen[:4] for s in ("standard", "counter_evidence")]
    packets, key = a2.make_packets(items)
    assert all("system" not in p for p in packets) and len(set(key)) == 8
    rows = []
    for p in packets:
        good = key[p["packet_id"]] == "counter_evidence"
        for scorer in ("sid", "rishab"):
            rows.append({"packet_id": p["packet_id"], "scorer": scorer, "qid": p["qid"],
                         "contradicting_finding": 2 if good else 0, "relevant_caveat": 2 if good else 1,
                         "no_unsupported_claim": 2})
    res = a2.analyze(pd.DataFrame(rows), key)
    assert res["means"]["counter_evidence"] > res["means"]["standard"] and res["n_claims"] == 4
