// Builds slides/cer_slides.pptx from results/preliminary_llm/*.csv (numbers are read, never typed).
// Run: node slides/build_deck.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const RES = path.join(ROOT, "results", "preliminary_llm");

function readCsv(file) {
  const [head, ...rows] = fs.readFileSync(path.join(RES, file), "utf8").trim().split("\n");
  const cols = head.split(",");
  return rows.map((r) => Object.fromEntries(r.split(",").map((v, i) => [cols[i], v])));
}
const t1 = Object.fromEntries(readCsv("table_1_all_runs.csv").map((r) => [r.run, r]));
const sig = readCsv("table_6_significance.csv");
const m = (run, col = "ndcg@10") => parseFloat(t1[run][col]);

const CLAIM = "bm25__claim__none__none";
const NEG = "bm25__negation__none__none";
const ALL4 = "bm25__all4__rrf__none";
const gainPct = Math.round(((m(ALL4) - m(CLAIM)) / m(CLAIM)) * 100);
const pAll4 = parseFloat(sig.find((r) => r.system === ALL4 && r.versus === CLAIM && r.metric === "ndcg@10").p);
const fmtP = pAll4 < 0.001 ? "p < 0.001" : `p = ${pAll4.toFixed(3)}`;

const INK = "14213D", PANEL = "1E2D52", ICE = "CADCFC", RED = "E4572E", AMBER = "F4A261",
  SLATE = "8D99AE", MUTED = "5C677D", TINT = "EEF1F7", WHITE = "FFFFFF";

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.title = "Counter-Evidence Retrieval";
pres.author = "Siddharth Sheth, Rishab Madhugiri";

// ---------- Slide 1: the project ----------
const s1 = pres.addSlide();
s1.background = { color: INK };
s1.addText("Retrieving the evidence that disagrees", {
  x: 0.5, y: 0.3, w: 9, h: 0.65, fontFace: "Cambria", fontSize: 34, bold: true, color: WHITE, margin: 0, isTextBox: true,
});
s1.addText("Search engines return pages that agree with a claim. We rank the documents that contradict or qualify it.", {
  x: 0.5, y: 1.0, w: 9, h: 0.55, fontFace: "Calibri", fontSize: 16, color: ICE, margin: 0, isTextBox: true,
});

s1.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 1.7, w: 4.4, h: 2.5, fill: { color: PANEL }, objectName: "example card" });
s1.addText("EXAMPLE CLAIM", { x: 0.7, y: 1.82, w: 4.0, h: 0.3, fontFace: "Calibri", fontSize: 12, bold: true, color: AMBER, margin: 0, isTextBox: true });
s1.addText("“Intermittent fasting produces significantly greater weight loss than continuous calorie restriction over 12-month interventions.”", {
  x: 0.7, y: 2.15, w: 4.0, h: 1.45, fontFace: "Cambria", fontSize: 16, italic: true, color: WHITE, margin: 0, valign: "top", isTextBox: true,
});
s1.addText("Good results: trials that find no difference when calories are matched, or an edge only in the short term.", {
  x: 0.7, y: 3.55, w: 4.0, h: 0.55, fontFace: "Calibri", fontSize: 12, color: ICE, margin: 0, valign: "top", isTextBox: true,
});

s1.addShape(pres.shapes.RECTANGLE, { x: 5.1, y: 1.7, w: 4.4, h: 2.5, fill: { color: PANEL }, objectName: "system card" });
s1.addText("OUR SYSTEM", { x: 5.3, y: 1.82, w: 4.0, h: 0.3, fontFace: "Calibri", fontSize: 12, bold: true, color: AMBER, margin: 0, isTextBox: true });
const steps = [
  "LLM writes counter-queries (4 styles)",
  "BM25 per query, fused with RRF",
  "Stance reranker demotes docs that agree",
  "Score with nDCG@10 and trap rate",
];
steps.forEach((t, i) => {
  const y = 2.2 + i * 0.47;
  s1.addShape(pres.shapes.OVAL, { x: 5.3, y: y + 0.02, w: 0.32, h: 0.32, fill: { color: RED }, objectName: `step ${i + 1} badge` });
  s1.addText(String(i + 1), { x: 5.3, y: y + 0.02, w: 0.32, h: 0.32, fontFace: "Calibri", fontSize: 12, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true });
  s1.addText(t, { x: 5.75, y, w: 3.55, h: 0.36, fontFace: "Calibri", fontSize: 14, color: WHITE, valign: "middle", margin: 0, isTextBox: true });
});

const chips = [["3  Contradicts", RED], ["2  Qualifies", AMBER], ["1  Supports (trap)", SLATE], ["0  Irrelevant", "4A5878"]];
chips.forEach(([label, color], i) => {
  s1.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5 + i * 2.3, y: 4.4, w: 2.1, h: 0.42, rectRadius: 0.08, fill: { color }, objectName: `label chip ${i}` });
  s1.addText(label, { x: 0.5 + i * 2.3, y: 4.4, w: 2.1, h: 0.42, fontFace: "Calibri", fontSize: 13, bold: true, color: i === 1 ? INK : WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true });
});
s1.addText("49 claims  |  4 domains  |  7,285 passages (abstracts + reports)  |  graded 0 to 3 relevance labels", {
  x: 0.5, y: 5.0, w: 9, h: 0.3, fontFace: "Calibri", fontSize: 12, color: ICE, margin: 0, isTextBox: true,
});
s1.addNotes("Problem: given a factual claim, retrieve documents that contradict or qualify it. Topically similar documents that agree with the claim are the trap. Four-level labels: 3 contradicts, 2 qualifies, 1 supports (trap), 0 irrelevant. Relevant means label 2 or 3.");

// ---------- Slide 2: findings ----------
const s2 = pres.addSlide();
s2.background = { color: WHITE };
s2.addText(`Counter-queries beat the raw claim by ${gainPct}%`, {
  x: 0.5, y: 0.25, w: 9, h: 0.6, fontFace: "Cambria", fontSize: 30, bold: true, color: INK, margin: 0, isTextBox: true,
});

const bars = [
  ["Naive negation", m(NEG), SLATE],
  ["Raw claim", m(CLAIM), SLATE],
  ["Failed replication", m("bm25__style_failed_replication__rrf__none"), INK],
  ["Negation style", m("bm25__style_negation__rrf__none"), INK],
  ["Alt. explanation", m("bm25__style_alt_explanation__rrf__none"), INK],
  ["All 4 fused", m(ALL4), RED],
  ["Boundary conditions", m("bm25__style_boundary__rrf__none"), INK],
].sort((a, b) => a[1] - b[1]);
// Bar graphic drawn from shapes so it renders in every viewer (native charts do not in Quick Look).
s2.addText("nDCG@10 by query method (49 claims)", {
  x: 0.5, y: 0.98, w: 5.4, h: 0.35, fontFace: "Calibri", fontSize: 14, bold: true, color: INK, margin: 0, isTextBox: true,
});
const BAR_X = 2.3, SCALE = 5.0, PITCH = 0.42, TOP = 1.45;
bars.slice().reverse().forEach(([label, v, color], i) => {
  const y = TOP + i * PITCH;
  s2.addText(label, { x: 0.5, y, w: 1.7, h: 0.3, fontFace: "Calibri", fontSize: 12, color: INK, align: "right", valign: "middle", margin: 0, isTextBox: true });
  s2.addShape(pres.shapes.RECTANGLE, { x: BAR_X, y, w: v * SCALE, h: 0.3, fill: { color }, objectName: `bar ${label}` });
  s2.addText(v.toFixed(2), { x: BAR_X + v * SCALE + 0.08, y, w: 0.6, h: 0.3, fontFace: "Calibri", fontSize: 12, bold: true, color: INK, valign: "middle", margin: 0, isTextBox: true });
});

const stats = [
  [`+${gainPct}%`, `nDCG@10, all 4 fused vs raw claim (${fmtP}, paired test)`, RED],
  [`${m(NEG).toFixed(2)} vs ${m(CLAIM).toFixed(2)}`, "Naive “not” queries give no gain over the raw claim", INK],
  [`${m(CLAIM, "trap@10").toFixed(2)} → ${m(ALL4, "trap@10").toFixed(2)}`, "Trap rate (top 10 that merely agree) rises too: the reranker’s job", INK],
];
stats.forEach(([big, label, color], i) => {
  const y = 1.0 + i * 1.18;
  s2.addText(big, { x: 6.2, y, w: 3.4, h: 0.55, fontFace: "Cambria", fontSize: 30, bold: true, color, margin: 0, valign: "middle", isTextBox: true });
  s2.addText(label, { x: 6.2, y: y + 0.55, w: 3.4, h: 0.5, fontFace: "Calibri", fontSize: 12, color: MUTED, margin: 0, valign: "top", isTextBox: true });
});

s2.addShape(pres.shapes.RECTANGLE, { x: 0.4, y: 4.6, w: 9.2, h: 0.62, fill: { color: TINT }, objectName: "feedback box" });
s2.addText([
  { text: "Feedback wanted: ", options: { bold: true, color: RED } },
  { text: "Is an LLM judge acceptable for relevance labels? Which query style would you add?", options: { color: INK } },
], { x: 0.55, y: 4.6, w: 8.9, h: 0.62, fontFace: "Calibri", fontSize: 14, valign: "middle", margin: 0, isTextBox: true });
s2.addText("Preliminary: labels come from an LLM judge (1,238 pairs, top 10 of 7 BM25 runs), not yet human-adjudicated.", {
  x: 0.4, y: 5.28, w: 9.2, h: 0.25, fontFace: "Calibri", fontSize: 10, color: MUTED, margin: 0, isTextBox: true,
});
s2.addNotes(`Boundary-condition queries alone (${m("bm25__style_boundary__rrf__none").toFixed(3)}) score above the four-way fusion (${m(ALL4).toFixed(3)}); that difference is untested. Recall and MAP are not shown because only the top 10 of each run was judged. Labels are from an LLM judge and will be replaced by human adjudicated labels.`);

pres.writeFile({ fileName: path.join(__dirname, "cer_slides.pptx") }).then((f) => console.log("wrote", f));
