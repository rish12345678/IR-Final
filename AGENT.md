# AGENTS.md: Counter-Evidence Retrieval (CS 4220)

Team: Siddharth Sheth, Rishab Madhugiri. Target grade: **A** (every milestone in the grade contract, all four tiers).

Read this whole file before writing code. When this file and the progress report disagree, the **grade contract (Section 4 of the report)** wins, and the specific resolutions are listed under "Known inconsistencies" below.

---

## 1. Task definition

Given a factual claim (often from an LLM-generated research report), retrieve documents from a fixed general corpus that **contradict** or **qualify** the claim, not documents that merely share its topic or confirm it.

Graded relevance labels (these are the only legal values in qrels):

| Label | Name | Meaning |
|---|---|---|
| 3 | Contradicts | Disputes the core assertion, direction of effect, or causal mechanism. |
| 2 | Qualifies | Accepts the premise only under narrow conditions: subpopulations, time windows, doses, settings, or methodological caveats that break broad generalization. |
| 1 | Supports (trap) | On topic and confirms or restates the claim. NON-relevant. Used to measure the topical-support trap. |
| 0 | Irrelevant | Unrelated, or keyword overlap only. NON-relevant. |

Relevant = label >= 2. Labels 1 and 0 are both non-relevant for every metric except the trap rate.

---

## 2. Grade contract as a checklist

Every item has an ID. Reference the ID in commit messages, script docstrings, and report tables (e.g. `# implements A2`). Do not mark an item done until its output artifact exists and is produced by `scripts/reproduce_all.py`.

### Tier B (baseline)
- **B1** Build a fixed multi-domain corpus (scientific abstracts + news + report passages) and index it with BM25. This is the main index for everything else.
- **B2** 35 claims across 4 domains (health/nutrition, economics, technology, science), each with a narrative defining what counts as 3/2/1/0.
- **B3** Pool >= 15 candidates per claim from BM25 (raw claim) + initial counter-queries. Annotate on the 4-level scale (>= 525 pairs).
- **B4** Baseline 1: raw claim -> BM25.
- **B5** Baseline 2: naive negation ("not", "no evidence", etc. prepended/inserted) -> BM25.
- **B6** Main system: LLM counter-query generator (negations + edge cases + caveats), each sub-query run against retrievers, results fused into one ranking.
- **B7** Evaluate all systems on nDCG@10 (graded), MAP, Recall@20.
- **B8** 6-7 page final report + dataset + code.

### Tier B+ (all of B, plus)
- **BP1** Scale to 50 claims (~750 pairs), balanced across the 4 domains and across contestedness (famously contested -> widely accepted but with important caveats).
- **BP2** Both annotators independently label an overlapping set (see Known inconsistencies: use 15 claims, >= 150 pairs) before adjudication. Report Cohen's kappa.
- **BP3** Trap rate per system: fraction of top-10 results labeled 1 (Supports).
- **BP4** Split the generator into 4 styles: (1) direct negation, (2) boundary conditions, (3) alternative explanations, (4) failed replications.
- **BP5** Ablation: each style alone vs. all four fused.

### Tier A- (all of B+, plus)
- **AM1** Stance-aware LLM reranker over the top 30: reads claim + document, scores whether the doc pushes back on / limits the claim, demotes documents that secretly agree.
- **AM2** Run every retrieval method with and without the reranker (full 2x factorial) to separate "better candidates" from "better filtering".
- **AM3** Manual error analysis: >= 20 failures of the best system, grouped into named bins, with examples in the report.

### Tier A (all of A-, plus)
- **A1** Stratify the 50 claims by the `tag` column: `direct` (full refutation) vs `nuance` (caveats/edge cases). Report all metrics per stratum; state where reformulation helps most vs. where reranking helps most.
- **A2** On 15 claims, generate LLM research summaries from top-5 standard retrieval vs. top-5 counter-evidence retrieval. Score them **blind** on whether they surface the relevant caveats/counter-evidence.
- **A3** Public repo: annotated dataset, narratives, corpus indexing scripts, eval scripts, and ONE script that reproduces every table in the report.

---

## 3. Repository layout

```
.
├── AGENTS.md
├── README.md
├── pyproject.toml
├── configs/
│   ├── corpus.yaml          # sources, sizes, chunking
│   ├── retrieval.yaml       # BM25 params, dense model, depths, RRF k
│   └── llm.yaml             # model names, temperatures, prompt versions
├── data/
│   ├── claims/claims.tsv    # the claim sheet (schema in §4.1), source of truth
│   ├── corpus/              # corpus.jsonl (+ raw/ downloads, gitignored if large)
│   ├── pools/               # pool_<claim_id>.jsonl, docs sent to annotators
│   ├── annotations/
│   │   ├── raw/sid/ raw/rishab/   # independent labels, never edited after submission
│   │   └── adjudicated/           # final labels after disagreement resolution
│   └── qrels/qrels.txt      # TREC qrels built ONLY from adjudicated/
├── prompts/                 # versioned prompt files, e.g. negation_v1.txt
├── src/cer/
│   ├── corpus/              # download, clean, chunk, dedupe
│   ├── index/               # bm25.py, dense.py
│   ├── queries/             # baselines.py, generator.py (4 styles)
│   ├── fusion/rrf.py
│   ├── rerank/stance.py
│   ├── pooling/pool.py
│   ├── eval/                # metrics.py, trap.py, agreement.py, strata.py
│   ├── summaries/           # A2 summary generation + blind scoring packets
│   └── llm/client.py        # single cached LLM wrapper, all calls go through here
├── runs/                    # TREC run files, one per system configuration
├── results/                 # CSV/markdown tables consumed by the report
├── analysis/errors.md       # AM3 error bins
├── scripts/
│   ├── build_corpus.py
│   ├── build_index.py
│   ├── make_pools.py
│   ├── run_all.py
│   ├── evaluate.py
│   └── reproduce_all.py     # A3: regenerates every table from scratch
└── tests/
```

Stack defaults (change only with a reason recorded in the commit): Python 3.11, Pyserini (or `bm25s` if Java is a problem) for BM25, `sentence-transformers` for dense retrieval with a FAISS flat index, `ir_measures` or `pytrec_eval` for metrics, `scikit-learn` for kappa, `pandas` for tables.

---

## 4. Data schemas

### 4.1 Claim sheet (`data/claims/claims.tsv`)

Tab-separated, one row per claim. Columns, exactly:

| Column | Type | Notes |
|---|---|---|
| `id` | str | Domain prefix + number: `H`, `E`, `T`, `S` (e.g. `H04`). Never reuse or renumber. |
| `domain` | enum | `health`, `economics`, `technology`, `science` |
| `source` | enum | `author` (written by us) or `llm_report` (extracted from an LLM research report) |
| `source_note` | str | Provenance, e.g. `progress report Example 3`, `report_H04 MD File` |
| `claim` | str | The claim text. This is the ONLY field the query generator may see. |
| `tag` | enum | `direct` or `nuance`. Drives the A1 strata. |
| `contestedness` | enum | `high`, `medium`, `low` |
| `narrative` | str | "Claim restated: ... Contradicts (3): ... Qualifies (2): ... Supports (1): ... Irrelevant (0): ..." For annotators only. |
| `seed queries` | str | Pipe-separated (`|`) topical queries used ONLY to gather corpus documents. |

Write a validator (`src/cer/claims.py`) that fails loudly on: unknown enum values, duplicate IDs, a narrative missing any of the four label sections, empty seed queries, or a claim that does not end in a period. Run it in CI and at the top of `reproduce_all.py`.

### 4.2 Corpus (`data/corpus/corpus.jsonl`)

```json
{"docid": "pm_12345678", "source_type": "abstract|news|report|web", "title": "...", "text": "...", "url": "...", "year": 2021}
```

- `docid` is stable and prefixed by origin. Never regenerate IDs between runs.
- Passages: chunk long documents to ~200-300 words with overlap; chunk docids are `<parent>#p<n>`.
- Dedupe near-duplicates (MinHash or normalized-title match) before indexing.
- The corpus is **frozen** once annotation begins. Record its SHA-256 in `results/corpus_manifest.json`.

### 4.3 Runs and qrels

- Runs: standard TREC format `qid Q0 docid rank score run_name`, depth 100 (rerank only touches top 30; positions 31-100 keep their first-stage order below the reranked block).
- Qrels: TREC format `qid 0 docid label`, built by script from `annotations/adjudicated/` only.
- Run naming: `<retriever>__<queries>__<fusion>__<rerank>`, e.g. `bm25__claim__none__none`, `hybrid__all4__rrf__stance`.

---

## 5. Pipeline

### 5.1 Corpus (B1)
Gather documents per claim using the `seed queries` column against public sources (e.g. PubMed/OpenAlex/Semantic Scholar abstracts for science/health, a news or web passage source for economics/tech). Also include **distractor** documents from other claims' seeds so the corpus is genuinely multi-domain and retrieval is non-trivial. Keep source choices in `configs/corpus.yaml`.

**Corpus verification gate:** before a claim is final, it must have at least 3 (target 5) documents labeled 2 or 3. Claims that fail are replaced, not kept with empty relevance. Log replacements in `data/claims/CHANGELOG.md`.

### 5.2 Retrievers
- BM25 over title + text (B1).
- Dense bi-encoder over the same passages (named in the report's overview; needed for fusion and the hybrid runs).
- Hybrid = RRF over BM25 and dense for the same query.

### 5.3 Query processing
- **B4** `claim`: raw claim text.
- **B5** `negation`: deterministic rule-based negation (insert "not"/"no evidence that"). No LLM. Keep it intentionally naive; it exists to show surface negation fails.
- **B6/BP4** `generator`: LLM produces counter-queries per style. Prompts live in `prompts/<style>_v<N>.txt`:
  1. `negation`: the claim flipped into a natural search query using null-result vocabulary.
  2. `boundary`: subpopulations, doses, durations, settings where the claim fails.
  3. `alt_explanation`: confounders and alternative causal factors.
  4. `failed_replication`: replication, meta-analysis, "no statistically significant", "null effect", "publication bias".
- Generate K queries per style (default K=3, in `configs/llm.yaml`), temperature fixed, outputs cached to `cache/queries/<prompt_version>/<claim_id>.json`.
- **Fusion:** RRF with k=60 across all sub-query runs (and across retrievers for hybrid). Fuse within a style for single-style ablations; fuse across styles for `all4`.

### 5.4 Stance reranker (AM1)
- Input: claim + document text. Output: JSON `{"stance": "contradicts|qualifies|supports|irrelevant", "score": 0-1, "rationale": "..."}`.
- Rerank top 30 by score; documents classified `supports` must land below every `contradicts`/`qualifies` document.
- The reranker prompt must NOT include the narrative (see §7, leakage).
- Cache by `(prompt_version, claim_id, docid)`.

### 5.5 Experiment matrix (BP5, AM2, A1)

Run every cell. Each is one run file.

| Queries \ Rerank | none | stance |
|---|---|---|
| claim (B4) | x | x |
| negation (B5) | x | x |
| negation style only | x | x |
| boundary only | x | x |
| alt_explanation only | x | x |
| failed_replication only | x | x |
| all4 fused | x | x |

Repeat for retriever in {bm25, dense, hybrid}. Primary comparisons use BM25 (the contract's main index); dense/hybrid are supplementary.

---

## 6. Evaluation

### 6.1 Metrics (B7, BP3)
- **nDCG@10**, graded gains: label 3 -> gain 2, label 2 -> gain 1, labels 1/0 -> gain 0. State this mapping in the report. Also report a variant with gains 3->1, 2->1 in an appendix as a robustness check.
- **MAP** and **Recall@20**: binary, relevant = label >= 2.
- **Trap@10** = (# top-10 docs labeled 1) / 10, averaged over claims. Lower is better. Report alongside **Relevant@10** so a system cannot "win" trap rate by returning irrelevant documents.
- **Judged@10**: fraction of top-10 docs that have a qrel. Report for every run (see §7, pooling).
- Significance: paired two-sided randomization test (or paired t-test) over claims, main system vs. each baseline, and rerank vs. no-rerank for each query method. Report p-values; with 50 claims do not overclaim.

### 6.2 Inter-annotator agreement (BP2)
- Both annotators label the overlap set independently in `annotations/raw/<name>/`. No discussion until both are submitted.
- Report Cohen's kappa on the 4 labels, quadratic-weighted kappa, and kappa on the binary relevant/non-relevant collapse. Include a confusion matrix; the 2-vs-1 cell is the one the report cares about.
- Adjudicated labels go in `annotations/adjudicated/`; raw files are never overwritten.

### 6.3 Strata (A1)
Split every metric by `tag` (`direct` vs `nuance`), and secondarily by `contestedness`. Produce one table per stratum and a short delta table: (reformulation gain over B4) vs (reranker gain over no-rerank), per stratum.

### 6.4 Error analysis (AM3)
Sample >= 20 failures of the best system: a relevant (2/3) doc ranked below 20, or a label-1 doc in the top 3. Write each to `analysis/errors.md` with claim, doc, rank, label, and bin. Starting bins (rename as data dictates): negation-insensitive retrieval, query drift into irrelevant topics, reranker fooled by hedged-support language, qualifier mislabeled as support, corpus gap.

### 6.5 Summary evaluation (A2)
- 15 claims, balanced across domains and strata.
- For each claim: summary_std from top-5 of B4, summary_cer from top-5 of best system. Same summarizer prompt, same model, same length cap.
- Blind packets: shuffle order, strip system names, assign random IDs; key stored separately in `results/a2_key.json` (not opened until scoring is done).
- Rubric (0-2 each): surfaces a contradicting finding; surfaces a relevant caveat/boundary; makes no unsupported claim. Both teammates score; report agreement and the paired difference.

---

## 7. Hard rules (do not break these)

1. **No narrative leakage.** The counter-query generator and the stance reranker receive only `claim` (and doc text for the reranker). Narratives describe the answer; feeding them in invalidates the results. Write a test that asserts generator/reranker prompts never contain narrative text.
2. **Agents never create labels.** Coding agents must not write, edit, or "fill in" files under `data/annotations/` or `data/qrels/`. LLM stance outputs are system predictions, never ground truth. Pre-labeling to speed annotation is allowed only if written to a clearly separate `data/prelabels/` and hidden from annotators until they finish.
3. **Pooling covers every system.** The contract's minimum pool is top results from BM25 + initial counter-queries, but later runs (single styles, reranked, dense) will retrieve unjudged documents and look artificially bad. Before final evaluation, pool top-10 from **every** run in §5.5 and annotate the new docs. Report Judged@10; if any run falls below ~0.9, say so.
4. **Frozen artifacts.** After annotation starts, the corpus, docids, and claim IDs are frozen. Changes require a CHANGELOG entry and re-running affected annotation.
5. **All LLM calls go through `src/cer/llm/client.py`**, which caches responses on disk keyed by (model, prompt_version, input hash), records model name + temperature, and supports an offline mode that only reads cache. `reproduce_all.py` must work in offline mode from the committed cache.
6. **Determinism.** Fixed seeds, pinned dependency versions, pinned model identifiers. No "latest" model aliases.
7. **No secrets in the repo.** API keys via environment variables only.
8. **Tables come from code.** Every number in the report is produced by a script into `results/`. No hand-edited tables.

---

## 8. Reproduce script (A3)

`python scripts/reproduce_all.py [--offline]` must, in order:
1. Validate `claims.tsv`.
2. Verify the corpus hash against `results/corpus_manifest.json` (or rebuild if `--rebuild-corpus`).
3. Build or load indexes.
4. Generate (or load cached) counter-queries.
5. Produce every run in §5.5.
6. Build qrels from adjudicated annotations.
7. Compute all metrics, significance tests, agreement, strata, and trap rates.
8. Write every report table to `results/` as both CSV and markdown, named `table_<n>_<slug>`.

Exit non-zero if any step fails. Target: full run from cache in under 30 minutes on a laptop.

---

## 9. Current state of the claim sheet (as of the progress report)

14 of 50 claims drafted:
- Health: H01-H07 (7). Economics: E01-E03 (3). Technology: T01-T02 (2). Science: S01-S02 (2).
- Tag: direct 7 (H01, H02, H03, H04, H07, E01, S02), nuance 7 (H05, H06, E02, E03, T01, T02, S01). Keep this roughly 25/25 at 50 claims.
- Contestedness: only `high` and `medium` so far. **BP1 requires `low` claims** (widely accepted, but with important caveats). Add these.
- Source: 10 `author`, 4 `llm_report`. The task is framed around LLM-generated reports, so weight new claims toward `llm_report`.

Remaining to add: 36 claims. Target final distribution ~12-13 per domain, so roughly 6 health, 10 economics, 10 technology, 10 science.

Agents may draft candidate claims and narratives into `data/claims/drafts.tsv` for human review, but never append directly to `claims.tsv`.

---

## 10. Known inconsistencies in the progress report (resolved)

- **Overlap set size:** Section 3 says a 15-claim double-annotated subset; the contract says 10 claims / 150 pairs. Use **15 claims**, which satisfies both.
- **Tier labels:** The contract text lists "B", "Additional for a B", "A", "Additional for an A". These are B, B+, A-, A. Treat them as cumulative.
- **Garbled numbers from PDF extraction:** "nDCG10" = nDCG@10; "67 page" = 6-7 page; "35 retrievable" = 3-5 retrievable contradicting/qualifying documents per claim.
- **Dense retrieval:** the overview mentions BM25 and dense; the B tier only requires BM25. Implement both; report BM25 as primary.

---

## 11. Working conventions for agents

- Before starting a task, name the checklist ID it serves. If it serves none, ask before building it.
- Small PRs, one checklist item each. Include the command used to verify it.
- Every new script gets a `--help`, a docstring stating inputs/outputs, and a smoke test on 2 claims in `tests/`.
- When a design choice is not covered here, pick the simplest option, implement it behind a config flag, and note it in `DECISIONS.md` with a one-line rationale.
- Do not use em dashes in any prose you write for this repo (README, report drafts, comments).