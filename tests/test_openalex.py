from cer.corpus import openalex

WORDS = " ".join(f"w{i}" for i in range(60))
INV = {w: [i] for i, w in enumerate(WORDS.split())}


def work(**over):
    w = {"id": "https://openalex.org/W123", "title": "T", "type": "article", "publication_year": 2020,
         "abstract_inverted_index": INV, "primary_location": {"landing_page_url": "http://x"}}
    w.update(over)
    return w


def test_abstract_reconstruction_and_mapping():
    assert openalex.abstract_from_index({"b": [1], "a": [0], "c": [2, 3]}) == "a b c c"
    d = openalex.to_doc(work())
    assert d["docid"] == "oa_W123" and d["source_type"] == "abstract" and d["text"] == WORDS
    assert openalex.to_doc(work(type="report"))["source_type"] == "report"
    assert openalex.to_doc(work(type="dataset")) is None
    assert openalex.to_doc(work(abstract_inverted_index={"short": [0]})) is None
    assert openalex.to_doc(work(title="")) is None


def test_fetch_uses_disk_cache(tmp_path, monkeypatch):
    calls = []

    class R:
        status_code, ok = 200, True
        def json(self): return {"results": [work()]}

    monkeypatch.setattr(openalex.requests, "get", lambda *a, **k: calls.append(1) or R())
    assert len(openalex.fetch("q", "article", 5, tmp_path, pause=0)) == 1
    assert len(openalex.fetch("q", "article", 5, tmp_path, pause=0)) == 1
    assert len(calls) == 1
