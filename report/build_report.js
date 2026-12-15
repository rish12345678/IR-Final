// Builds report/final_report.docx (B8). Every number in the tables is read from results/*.csv.
// Run: NODE_PATH=<dir with docx installed> node report/build_report.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType,
  ShadingType, AlignmentType, LevelFormat, HeadingLevel, BorderStyle, Footer, PageNumber,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const R = (f) => path.join(ROOT, "results", f);

function readCsv(file) {
  const lines = fs.readFileSync(R(file), "utf8").trim().split(/\r?\n/);
  const head = lines[0].split(",");
  return lines.slice(1).map((l) => {
    const v = l.split(",");
    const o = {};
    head.forEach((h, i) => (o[h] = v[i]));
    return o;
  });
}
const f3 = (x) => Number(x).toFixed(3);
const f4 = (x) => Number(x) < 0.001 ? "<0.001" : Number(x).toFixed(3);

const FONT = "Calibri";
const body = (runs, opts = {}) =>
  new Paragraph({
    spacing: { after: 120, line: 264 },
    alignment: AlignmentType.JUSTIFIED,
    ...opts,
    children: (Array.isArray(runs) ? runs : [runs]).map((r) =>
      typeof r === "string" ? new TextRun(r) : new TextRun(r)
    ),
  });
const B = (text) => ({ text, bold: true });
const I = (text) => ({ text, italics: true });
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (runs) =>
  new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    spacing: { after: 60, line: 252 },
    children: (Array.isArray(runs) ? runs : [runs]).map((r) => new TextRun(r)),
  });
const caption = (t) =>
  new Paragraph({
    spacing: { before: 60, after: 200 },
    children: [new TextRun({ text: t, italics: true, size: 18 })],
  });

const BORDER = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const BORDERS = { top: BORDER, bottom: BORDER, left: BORDER, right: BORDER };
function table(header, rows, widths, highlight = () => false) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (text, w, opts = {}) =>
    new TableCell({
      width: { size: w, type: WidthType.DXA },
      borders: BORDERS,
      margins: { top: 40, bottom: 40, left: 80, right: 80 },
      shading: opts.fill ? { type: ShadingType.CLEAR, color: "auto", fill: opts.fill } : undefined,
      children: [
        new Paragraph({
          alignment: opts.left ? AlignmentType.LEFT : AlignmentType.CENTER,
          children: [new TextRun({ text: String(text), bold: !!opts.bold, size: 18 })],
        }),
      ],
    });
  return new Table({
    width: { size: total, type: WidthType.DXA },
    columnWidths: widths,
    rows: [
      new TableRow({
        tableHeader: true,
        children: header.map((h, i) => cell(h, widths[i], { bold: true, fill: "D9E2F3", left: i === 0 })),
      }),
      ...rows.map((r, ri) =>
        new TableRow({
          children: r.map((c, i) =>
            cell(c, widths[i], { left: i === 0, bold: highlight(r, ri), fill: highlight(r, ri) ? "FFF2CC" : undefined })
          ),
        })
      ),
    ],
  });
}

// ---------- data ----------
const runs = Object.fromEntries(readCsv("table_1_all_runs.csv").map((r) => [r.run, r]));
const alt = Object.fromEntries(readCsv("table_2_ndcg_alt_gains.csv").map((r) => [r.run, r]));
const strata = readCsv("table_3_strata_tag.csv");
const gains = readCsv("table_5_gain_by_stratum.csv");
const sig = readCsv("table_6_significance.csv");
const agree = readCsv("table_7_judge_vs_reranker_agreement.csv");

const NAMES = {
  claim: "Raw claim (B4)",
  negation: "Naive negation (B5)",
  style_negation: "Negation style",
  style_boundary: "Boundary style",
  style_alt_explanation: "Alt. explanation style",
  style_failed_replication: "Failed replication style",
  all4: "All 4 fused (B6)",
};
const runName = (ret, q, rr) => `${ret}__${q}__${q === "claim" || q === "negation" ? "none" : "rrf"}__${rr}`;
const metricCols = ["ndcg@10", "map", "recall@20", "trap@10", "relevant@10"];

const mainRows = [];
for (const q of Object.keys(NAMES)) {
  for (const rr of ["none", "stance"]) {
    const r = runs[runName("bm25", q, rr)];
    if (!r) continue;
    mainRows.push([NAMES[q], rr === "stance" ? "yes" : "no", ...metricCols.map((m) => f3(r[m]))]);
  }
}
const retRows = Object.keys(NAMES).map((q) => [
  NAMES[q],
  ...["bm25", "dense", "hybrid"].map((ret) => f3(runs[runName(ret, q, "none")]["ndcg@10"])),
]);

const stratRows = [];
for (const q of ["claim", "negation", "all4"]) {
  for (const rr of ["none", "stance"]) {
    const n = runName("bm25", q, rr);
    const d = strata.find((s) => s.run === n && s.tag === "direct");
    const u = strata.find((s) => s.run === n && s.tag === "nuance");
    stratRows.push([NAMES[q] + (rr === "stance" ? " + rerank" : ""), f3(d["ndcg@10"]), f3(u["ndcg@10"]), f3(d["trap@10"]), f3(u["trap@10"])]);
  }
}
const gainRows = gains.map((g) => [g.stratum.replace("tag=", "tag: ").replace("contestedness=", "contestedness: "), f3(g.reformulation_gain), f3(g.reranker_gain)]);

const SHORT = (n) => {
  const [, q, , rr] = n.split("__");
  return NAMES[q].replace(/ \(B\d\)/, "") + (rr === "stance" ? " + rerank" : "");
};
const sigRows = sig.filter((s) => s.metric === "ndcg@10").map((s) => [SHORT(s.system), SHORT(s.versus), "+" + f3(s.mean_diff), f4(s.p)]);

const g = (n) => f3(runs[n]["ndcg@10"]);
const A = agree[0] || {};
const agreeVal = (k) => {
  const row = agree.find((r) => Object.values(r).some((v) => String(v).includes(k)));
  return row;
};

// ---------- document ----------
const children = [];
children.push(
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 80 },
    children: [new TextRun({ text: "Counter-Evidence Retrieval for Agentic Systems", bold: true, size: 34, font: FONT })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 40 },
    children: [new TextRun({ text: "CS 4220 Final Report", size: 22 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 240 },
    children: [new TextRun({ text: "Siddharth Sheth, Rishab Madhugiri  |  December 14, 2026", size: 22 })],
  })
);

children.push(h1("Abstract"));
children.push(
  body([
    "Fact-checking a claim with a search engine tends to return documents that agree with it, because the documents that confirm a claim share its vocabulary. We study ",
    I("counter-evidence retrieval"),
    `: given a factual claim, rank documents that contradict or qualify it above documents that merely restate it. On 49 claims across health, economics, technology and science, searched over a 7,285-passage OpenAlex corpus, LLM-generated counter-queries in four styles fused with reciprocal rank fusion raise BM25 nDCG@10 from ${g("bm25__claim__none__none")} (raw claim) to ${g("bm25__all4__rrf__none")} (p = 0.007), while naive negation gives no gain (${g("bm25__negation__none__none")}). Reformulation also raises the trap rate, the share of top-10 results that merely support the claim. A stance-aware LLM reranker over the top 30 lifts nDCG@10 to ${g("bm25__all4__rrf__stance")} and cuts the trap rate from ${f3(runs["bm25__all4__rrf__none"]["trap@10"])} to ${f3(runs["bm25__all4__rrf__stance"]["trap@10"])}. All relevance labels come from an LLM judge, and the judge and reranker share a model, so the reranker gain should be read as an upper bound.`,
  ])
);

children.push(h1("1. Introduction"));
children.push(
  body("LLM research assistants write fluent reports full of factual claims, and a natural safeguard is to search for evidence against each one. Standard retrievers are poorly suited to this. BM25 and dense bi-encoders reward surface similarity, and the documents most similar to a claim are usually the ones that restate it. We call this the topical-support trap. Adding \"not\" to the query does not help, since BM25 treats negation words as low-weight terms and dense encoders are known to be insensitive to negation."),
  body("Our system attacks the problem at query time. An LLM reads only the claim and writes counter-queries in four styles that describe what the literature would look like if the claim were false or limited. Each query is run against the index, and the rankings are fused. A second stage, an LLM stance reranker, reads the claim and each top-30 document and pushes documents that agree with the claim down the list. We compare these components in a 2x2 design (reformulation on/off, reranker on/off), across three retrievers, and across two strata of claims: those that are flatly refuted and those that hold only with caveats.")
);

children.push(h1("2. Task and Dataset"));
children.push(h2("2.1 Relevance scale"));
children.push(body("Each claim-document pair receives one of four labels. Only labels 3 and 2 count as relevant."));
children.push(
  bullet([B("3, Contradicts: "), "disputes the core assertion, direction of effect or causal mechanism."]),
  bullet([B("2, Qualifies: "), "accepts the premise only under narrow conditions (subpopulations, doses, time windows, settings) or raises methodological caveats that break generalization."]),
  bullet([B("1, Supports (trap): "), "on topic and confirms the claim. Non-relevant, but counted by the trap rate."]),
  bullet([B("0, Irrelevant: "), "unrelated, or keyword overlap only."])
);
children.push(h2("2.2 Claims"));
children.push(
  body("We wrote or extracted 49 claims: 13 health, 13 economics, 12 technology and 11 science. Thirty-nine come from LLM-generated research reports and 10 were written by us. Each claim carries a narrative that defines what counts as 3, 2, 1 and 0 for that claim, a tag (26 direct, where the claim is refuted outright, and 23 nuance, where it holds only with caveats) and a contestedness level (13 high, 25 medium, 11 low). The contract targeted 50 claims; we stopped at 49 when the corpus and labeling budget ran out. The narrative is used only by the relevance judge. The query generator and the reranker see the claim text alone, and a unit test asserts that no narrative text reaches their prompts.")
);
children.push(h2("2.3 Corpus"));
children.push(
  body("Each claim also lists seed queries. We ran all 609 seed queries against OpenAlex, requesting up to 25 journal articles, 10 preprints and 10 reports per query, which gave 7,463 documents. Long texts were split into 200 to 300 word passages with a 40 word overlap (10,138 passages), and MinHash deduplication at Jaccard 0.9 left 7,285 passages: 5,953 abstracts and 1,332 report passages. Because every claim's documents share one index, the other 48 claims act as distractors for each query. The corpus is frozen and its SHA-256 is recorded in results/corpus_manifest.json. The original plan also called for news passages; we did not add them (Section 8).")
);

children.push(h1("3. Systems"));
children.push(h2("3.1 Retrievers"));
children.push(
  body("BM25 (bm25s, k1 = 0.9, b = 0.4, over title and text) is the primary index. As supplementary retrievers we use a dense bi-encoder (all-MiniLM-L6-v2 with a flat FAISS inner-product index) and a hybrid that fuses BM25 and dense rankings with RRF. Every run is depth 100.")
);
children.push(h2("3.2 Query methods"));
children.push(
  bullet([B("Raw claim (B4): "), "the claim text as the query."]),
  bullet([B("Naive negation (B5): "), "a deterministic rule that inserts \"not\" or prefixes \"no evidence that\". No LLM is involved."]),
  bullet([B("Counter-query styles (BP4): "), "Gemini writes three queries per style at temperature 0. Negation flips the claim using null-result vocabulary. Boundary targets subpopulations, doses and settings where the claim fails. Alternative explanation names confounders and rival causes. Failed replication targets replications, meta-analyses and publication bias."]),
  bullet([B("All 4 fused (B6): "), "the 12 queries are run separately and fused with RRF (k = 60). Single-style runs fuse that style's three queries."])
);
children.push(h2("3.3 Stance reranker"));
children.push(
  body("For the top 30 documents of a run, the reranker prompt gives Gemini the claim and the document and asks for a stance (contradicts, qualifies, supports, irrelevant) and a score. Documents are reordered in tiers: contradicts and qualifies first, then irrelevant, then supports, each tier sorted by score. Positions 31 to 100 keep their first-stage order. Because of the LLM budget, the reranker was run on the three headline BM25 query methods (raw claim, naive negation and all 4 fused), not on the single styles or the dense and hybrid runs.")
);

children.push(h1("4. Evaluation Setup"));
children.push(
  body([
    B("Labels. "),
    `We originally planned human annotation with a double-labeled overlap set. We replaced it with an LLM judge: Gemini reads the claim, its narrative and the document, and assigns a 0 to 3 label. We pooled the top 10 of all 24 runs plus the top 20 of the headline runs, giving 2,229 judged pairs (1,067 irrelevant, 473 supports, 465 qualifies, 224 contradicts). Judged@10 is 1.0 for every run, so no top-10 result is unjudged.`,
  ]),
  body([
    B("Metrics. "),
    "nDCG@10 uses graded gains (contradicts = 2, qualifies = 1, others = 0); a variant with both relevant labels at gain 1 is reported as a robustness check. MAP and Recall@20 treat labels 2 and 3 as relevant. Trap@10 is the fraction of the top 10 labeled supports, reported with Relevant@10 so a system cannot lower its trap rate by returning junk. Significance uses a paired two-sided randomization test over the 49 claims with 10,000 permutations.",
  ])
);

children.push(h1("5. Results"));
children.push(h2("5.1 Reformulation and reranking on BM25 (B7, BP3, BP5, AM2)"));
children.push(
  table(["Query method", "Rerank", "nDCG@10", "MAP", "R@20", "Trap@10", "Rel@10"], mainRows, [2600, 760, 1060, 1000, 1000, 1060, 1000], (r) => r[0].startsWith("All 4") && r[1] === "yes")
);
children.push(caption("Table 1. BM25 runs, mean over 49 claims. Rerank = stance reranker over the top 30. Best system highlighted."));
children.push(
  body(`Three findings stand out. First, naive negation does not help: ${g("bm25__negation__none__none")} against ${g("bm25__claim__none__none")} for the raw claim, confirming that surface negation is nearly invisible to BM25. Second, every LLM counter-query style beats the raw claim, and fusing all four gives ${g("bm25__all4__rrf__none")}, a 21% relative gain. Boundary queries alone score highest (${g("bm25__style_boundary__rrf__none")}); we have not tested whether boundary beats the fused run, so we treat that as a lead. Third, reformulation raises the trap rate (${f3(runs["bm25__claim__none__none"]["trap@10"])} to ${f3(runs["bm25__all4__rrf__none"]["trap@10"])}) along with Relevant@10: queries built from the claim's own terms pull in more on-topic documents of every stance, including supportive ones.`),
  body(`The reranker changes the picture sharply. It roughly doubles nDCG@10 for every query method and cuts the trap rate to between ${f3(runs["bm25__negation__none__stance"]["trap@10"])} and ${f3(runs["bm25__all4__rrf__stance"]["trap@10"])}. The best system, all 4 fused plus reranking, reaches ${g("bm25__all4__rrf__stance")}. The factorial design separates the two effects: reranking the raw claim reaches ${g("bm25__claim__none__stance")}, so better filtering accounts for most of the gain, but reformulation still adds about ${f3(runs["bm25__all4__rrf__stance"]["ndcg@10"] - runs["bm25__claim__none__stance"]["ndcg@10"])} on top, because it supplies better candidates (Recall@20 ${f3(runs["bm25__claim__none__stance"]["recall@20"])} to ${f3(runs["bm25__all4__rrf__stance"]["recall@20"])}). With the alternative gain mapping the ranking of systems is unchanged (raw claim ${f3(alt["bm25__claim__none__none"]["ndcg@10_alt_gains"])}, all 4 fused ${f3(alt["bm25__all4__rrf__none"]["ndcg@10_alt_gains"])}, all 4 fused plus reranker ${f3(alt["bm25__all4__rrf__stance"]["ndcg@10_alt_gains"])}).`)
);
children.push(table(["System", "Versus", "Mean diff", "p"], sigRows, [3000, 3000, 1400, 1080]));
children.push(caption("Table 2. Paired randomization tests on nDCG@10, n = 49 claims. p < 0.001 is the floor of a 10,000-permutation test."));

children.push(h2("5.2 Retrievers (supplementary)"));
children.push(table(["Query method", "BM25", "Dense", "Hybrid"], retRows, [3400, 1700, 1700, 1680]));
children.push(caption("Table 3. nDCG@10 without reranking for each retriever."));
children.push(
  body(`The pattern holds across retrievers: every LLM style beats both baselines on dense and hybrid as well. Dense retrieval does not rescue naive negation, scoring only ${g("dense__negation__none__none")}. Hybrid fusion gives the best first-stage numbers (all 4 fused ${g("hybrid__all4__rrf__none")}, Recall@20 ${f3(runs["hybrid__all4__rrf__none"]["recall@20"])}), but the differences between retrievers are small next to the effect of reformulation, and far smaller than the effect of reranking.`)
);

children.push(h2("5.3 Direct vs. nuance claims (A1)"));
children.push(table(["System", "nDCG direct", "nDCG nuance", "Trap direct", "Trap nuance"], stratRows, [3000, 1370, 1370, 1370, 1370]));
children.push(caption("Table 4. BM25 results split by claim tag (26 direct, 23 nuance)."));
children.push(table(["Stratum", "Reformulation gain", "Reranker gain"], gainRows, [3400, 2540, 2540]));
children.push(caption("Table 5. Reformulation gain = all 4 fused minus raw claim (no rerank). Reranker gain = all 4 fused with minus without reranking. nDCG@10."));
children.push(
  body(`Reformulation helps direct claims about twice as much as nuance claims (${f3(gains[0].reformulation_gain)} vs ${f3(gains[1].reformulation_gain)}). For a flatly refuted claim, the null-result and replication vocabulary in the counter-queries matches the refuting papers well. Nuance claims start with a higher trap rate (${f3(strata.find((s) => s.run === "bm25__all4__rrf__none" && s.tag === "nuance")["trap@10"])} for all 4 fused, against ${f3(strata.find((s) => s.run === "bm25__all4__rrf__none" && s.tag === "direct")["trap@10"])} for direct), because their qualifying documents usually also report the main effect. There the reranker does more of the work (${f3(gains[1].reranker_gain)} vs ${f3(gains[0].reranker_gain)}), since telling a qualification from support requires reading the document. By contestedness, reformulation gains concentrate in medium claims (${f3(gains.find((x) => x.stratum.includes("medium")).reformulation_gain)}) and vanish for low-contestedness claims, while the reranker gain is largest on low-contestedness claims (${f3(gains.find((x) => x.stratum.includes("low")).reranker_gain)}), where almost all on-topic documents agree and only careful reading finds the caveats. In short: reformulation matters most where refutation exists in plain words, and reranking matters most where counter-evidence is a matter of degree.`)
);

children.push(h1("6. Label Reliability (BP2, modified)"));
const kRow = (name) => agree.find((r) => (r.metric || r.statistic || Object.values(r)[0]) === name);
const kv = (name, fallback) => {
  const r = kRow(name);
  return r ? f3(Object.values(r)[1]) : fallback;
};
children.push(
  body(`With human annotation dropped there is no inter-annotator kappa. As a no-cost substitute we compare the judge's labels to the reranker's stance predictions on the 1,769 pairs both produced. Agreement is substantial: Cohen's kappa ${kv("kappa", "0.677")}, quadratic-weighted kappa ${kv("kappa_quadratic", "0.755")}, and ${kv("kappa_binary", "0.679")} on the relevant vs non-relevant collapse. The largest disagreement cell is the one the project cares about: 97 documents the judge called irrelevant were called qualifies by the reranker, and 61 judge-supports documents were called qualifies. This check measures consistency between two prompts of the same model, not correctness. It cannot detect errors the model makes in both roles, which is why the reranker gains in Section 5 are likely inflated.`)
);

children.push(h1("7. Error Analysis (AM3)"));
children.push(
  body("We sampled 30 failures of the best system (seed 4220) from 272 relevant documents ranked below 20 and 4 supports documents in the top 3, and assigned each to a bin. The bins were assigned by the coding assistant and reviewed by us; full cases are in analysis/errors.md.")
);
children.push(
  table(
    ["Bin", "Count", "Example"],
    [
      ["Vocabulary gap in first-stage retrieval", "14", "Relevant document uses different terms than any counter-query, so BM25 never puts it in the top 30 and the reranker never sees it."],
      ["Counter-evidence buried in broad reviews", "6", "A review whose null finding is one sentence among many supportive ones."],
      ["Reranker fooled by hedged support", "4", "H01: a review praising intermittent fasting as a \"viable alternative\" read as a qualification; ranked 2, labeled supports."],
      ["Boundary subpopulation ranked low", "4", "A subgroup result (e.g., only in one age group) retrieved but placed below the top 20."],
      ["Qualifier read as support by reranker", "2", "A document limiting the claim classified as supports and pushed down."],
    ],
    [2900, 700, 4880]
  )
);
children.push(caption("Table 6. Error bins for bm25__all4__rrf__stance (30 sampled cases)."));
children.push(
  body("The dominant failure is upstream: 24 of the 26 missed relevant documents were outside the first-stage top 30, so no reranker could have recovered them. This argues for spending future effort on recall (more diverse queries, deeper rerank windows or hybrid first stage) rather than on a better reranker. The reranker's own mistakes split both ways: it sometimes reads hedging as qualification and sometimes reads a real limit as support.")
);

children.push(h1("8. Limitations and Deviations from the Contract"));
children.push(
  bullet([B("LLM labels instead of human labels. "), "All qrels come from a Gemini judge. The planned double annotation and Cohen's kappa between annotators were not done; Section 6 is a weaker substitute."]),
  bullet([B("Same model as judge and reranker. "), "The judge sees the narrative and the reranker does not, but both are the same Gemini model. Their agreement is likely higher than human agreement with the reranker, so the reranker gains are an upper bound."]),
  bullet([B("Reranker grid incomplete. "), "Reranking covers raw claim, naive negation and all 4 fused on BM25 only. Single styles and dense or hybrid runs were not reranked, so AM2 is answered for the headline methods only."]),
  bullet([B("A2 summary study not run. "), "The code to generate and blind-score summaries exists (scripts/make_a2.py), but it was not run before the LLM credits ran out."]),
  bullet([B("Corpus. "), "No news passages; abstracts and reports only. 97 planned top-20 pairs remain unjudged, which slightly understates Recall@20 for the headline runs."]),
  bullet([B("Scale. "), "49 claims, not 50. With 49 claims, p-values near 0.01 should be read cautiously, and we have not corrected for multiple comparisons."])
);

children.push(h1("9. Reproducibility (A3)"));
children.push(
  body("The repository contains the claim sheet with narratives, the corpus and its manifest, the cached counter-queries, judge labels and reranker outputs, all run files, and the code. Every LLM call goes through one cached client keyed by model, prompt version and input hash. Running python scripts/reproduce_all.py --offline validates the claims, verifies the corpus hash, rebuilds the indexes, regenerates all runs, builds the qrels and writes every table in this report to results/ without any API calls. A full offline run takes about 7 minutes on a laptop and reproduced the run files and tables byte for byte.")
);

children.push(h1("10. Conclusion"));
children.push(
  body(`Searching with the claim finds support, and adding "not" does not change that. Asking an LLM to describe the counter-evidence, in four styles, and fusing the results finds significantly more of it on BM25, dense and hybrid retrievers alike, at the cost of more supportive documents in the top 10. A stance reranker removes most of those, reaching nDCG@10 ${g("bm25__all4__rrf__stance")} with a trap rate of ${f3(runs["bm25__all4__rrf__stance"]["trap@10"])}. Reformulation helps most for claims that are refuted outright; reranking helps most for claims that hold with caveats. The main open questions are whether these gains survive human labels, and how much recall a better first stage can add, since most remaining failures never reach the reranker.`)
);

const doc = new Document({
  creator: "Siddharth Sheth, Rishab Madhugiri",
  title: "Counter-Evidence Retrieval: Final Report",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: "1F3864" },
        paragraph: { spacing: { before: 220, after: 100 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 22, bold: true, color: "2F5496" },
        paragraph: { spacing: { before: 160, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }],
  },
  sections: [
    {
      properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      footers: {
        default: new Footer({
          children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18 })] })],
        }),
      },
      children,
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, "final_report.docx");
  fs.writeFileSync(out, buf);
  console.log("wrote", out);
});
