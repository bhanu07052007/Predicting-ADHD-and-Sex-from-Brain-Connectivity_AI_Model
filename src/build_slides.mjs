import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const RUNTIME = "C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1204-861-0_26.1204.861.0_x64__3k8sg7r9htsxt/dependencies";
process.env.RUNTIME_NODE_MODULES = path.join(RUNTIME, "node/node_modules");
process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES = process.env.RUNTIME_NODE_MODULES;
const ARTIFACT = path.join(RUNTIME, "node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs");
const SKILL = "C:/Users/bhanu/.codex/plugins/cache/openai-primary-runtime/presentations/26.1204.11421/skills/presentations";
const { Presentation, PresentationFile, FileBlob, registerPdfFontFace } = await import(pathToFileURL(ARTIFACT).href);
const { defineLayoutSlot, fillLayoutSlot } = await import(pathToFileURL(path.join(SKILL, "container_tools/native_layout_slots.mjs")).href);
const { resolvePresentationFont, makeSpeakerNotesParagraphs, finalizePresentation } = await import(pathToFileURL(path.join(SKILL, "container_tools/artifact_tool_utils.mjs")).href);

const W = 1280, H = 720;
const FONT = resolvePresentationFont();
const C = {
  navy: "#0B1830", navy2: "#132746", ink: "#15263D", muted: "#5C6D80",
  blue: "#356FE0", cyan: "#27A8B5", amber: "#DE9441", green: "#4D9876",
  paper: "#F5F7FA", white: "#FFFFFF", line: "#DCE3EA", softBlue: "#EAF1FD",
  softCyan: "#E8F6F7", softAmber: "#FFF3E4", softRose: "#FCEDE9", gray: "#8B98A7",
};
const NO_LINE = { style: "solid", fill: "none", width: 0 };
const fontPolicy = { basis: "default" };

function parseCsv(raw) {
  const lines = raw.trim().split(/\r?\n/);
  return lines.map((line) => {
    const cells = []; let value = "", quoted = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"' && line[i + 1] === '"' && quoted) { value += '"'; i++; }
      else if (ch === '"') quoted = !quoted;
      else if (ch === "," && !quoted) { cells.push(value); value = ""; }
      else value += ch;
    }
    cells.push(value); return cells;
  });
}
function addShape(slide, name, geometry, position, fill, line = NO_LINE) {
  return slide.shapes.add({ name, geometry, position, fill, line });
}
function addText(slide, name, text, position, options = {}) {
  const shape = slide.shapes.add({ name, geometry: "textbox", position, fill: "none", line: NO_LINE });
  shape.text = text;
  shape.text.style = {
    typeface: FONT, fontSize: `${options.pt ?? 16}pt`, color: options.color ?? C.ink,
    bold: options.bold ?? false, italic: options.italic ?? false,
    alignment: options.align ?? "left", verticalAlignment: options.valign ?? "middle",
    insets: options.insets ?? 0, autoFit: "shrinkText",
  };
  return shape;
}
function addRound(slide, name, x, y, w, h, fill = C.white, border = C.line, radius = "roundRect") {
  return addShape(slide, name, radius, { left: x, top: y, width: w, height: h }, fill,
    { style: "solid", fill: border, width: 1 });
}
function addLine(slide, name, x, y, w, h, color) {
  return addShape(slide, name, "rect", { left: x, top: y, width: w, height: h }, color, NO_LINE);
}
function setNotes(slide, cues, sources) {
  slide.speakerNotes.text = makeSpeakerNotesParagraphs({ cues, sources });
}
function addFooter(slide, text = "Source: project outputs generated from TRAIN_NEW; see speaker notes for file references.") {
  addLine(slide, "Footer rule", 64, 680, 1152, 1, C.line);
  addText(slide, "Footer source", text, { left: 66, top: 686, width: 1148, height: 21 }, { pt: 8.5, color: C.muted });
}

const presentation = Presentation.create({ slideSize: { width: W, height: H } });
const coverLayout = presentation.layouts.add("Cover layout");
const coverTitle = defineLayoutSlot(coverLayout, {
  name: "Cover title", type: "title", index: 0,
  position: { left: 76, top: 104, width: 650, height: 176 },
  style: { typeface: FONT, fontSize: "38pt", bold: true, color: C.white, insets: 0, autoFit: "shrinkText", verticalAlignment: "middle" },
});
const coverSubtitle = defineLayoutSlot(coverLayout, {
  name: "Cover subtitle", type: "subtitle", index: 1,
  position: { left: 80, top: 296, width: 610, height: 82 },
  style: { typeface: FONT, fontSize: "20pt", color: "#D6E3F2", insets: 0, autoFit: "shrinkText", verticalAlignment: "top" },
  bodySubtitle: false,
});
const bodyLayout = presentation.layouts.add("Body layout");
const bodyTitle = defineLayoutSlot(bodyLayout, {
  name: "Slide title", type: "title", index: 0,
  position: { left: 64, top: 42, width: 1152, height: 52 },
  style: { typeface: FONT, fontSize: "27pt", bold: true, color: C.ink, insets: 0, autoFit: "shrinkText", verticalAlignment: "middle" },
});
const bodySubtitle = defineLayoutSlot(bodyLayout, {
  name: "Slide subtitle", type: "subtitle", index: 1,
  position: { left: 66, top: 98, width: 1148, height: 38 },
  style: { typeface: FONT, fontSize: "14pt", color: C.muted, insets: 0, autoFit: "shrinkText", verticalAlignment: "middle" },
});
function addBodySlide(title, subtitle) {
  const slide = presentation.slides.add({ layoutId: bodyLayout.id, background: { fill: C.paper } });
  fillLayoutSlot(slide, bodyTitle, title);
  fillLayoutSlot(slide, bodySubtitle, subtitle);
  addLine(slide, "Title accent", 66, 142, 76, 4, C.blue);
  return slide;
}

const tableRows = parseCsv(await fs.readFile(path.join(ROOT, "outputs/table1.csv"), "utf8"));
const modelRows = tableRows.slice(1);
if (modelRows.length !== 11) throw new Error(`Expected 11 Table 1 models, got ${modelRows.length}`);
const modalityNames = ["Logistic Regression (metadata)", "Logistic Regression (connectivity)", "Logistic Regression (combined)"];
const modalityRows = modalityNames.map((name) => {
  const row = modelRows.find((candidate) => candidate[0] === name);
  if (!row) throw new Error(`Missing modality row: ${name}`);
  return row;
});
const modalityScores = modalityRows.map((row) => Number(row[3].split("±")[0].trim()));
const table2 = JSON.parse(await fs.readFile(path.join(ROOT, "outputs/table2.json"), "utf8"));
const manifest = JSON.parse(await fs.readFile(path.join(ROOT, "outputs/model_run.json"), "utf8"));

// Slide 1 — question, data and student identity.
{
  const slide = presentation.slides.add({ layoutId: coverLayout.id, background: { fill: C.navy } });
  const titleShape = fillLayoutSlot(slide, coverTitle, "Predicting ADHD and Sex\nfrom Brain Connectivity");
  titleShape.text.style = { typeface: FONT, fontSize: "38pt", bold: true, color: C.white, insets: 0, autoFit: "shrinkText", verticalAlignment: "middle" };
  const subtitleShape = fillLayoutSlot(slide, coverSubtitle, "A two-target machine-learning study combining functional connectivity with participant metadata");
  subtitleShape.text.style = { typeface: FONT, fontSize: "20pt", color: "#D6E3F2", insets: 0, autoFit: "shrinkText", verticalAlignment: "top" };
  addText(slide, "Project label", "PRML FINAL PROJECT", { left: 80, top: 54, width: 440, height: 30 }, { pt: 12, color: "#82D4DE", bold: true });
  addText(slide, "Student details", "A. Bhanu Venkata Naga Sai  |  CS24B1032", { left: 80, top: 554, width: 620, height: 34 }, { pt: 15, color: C.white, bold: true });
  addText(slide, "Data description", "Two outcomes   •   metadata + 19,900 connectivity features", { left: 80, top: 602, width: 650, height: 30 }, { pt: 12, color: "#B8C9DB" });
  addRound(slide, "Cover highlight", 80, 466, 540, 60, C.navy2, "#29405D");
  addText(slide, "Cover score framing", "Paired weighted F1 keeps both targets in view", { left: 101, top: 478, width: 500, height: 34 }, { pt: 15, color: C.white, bold: true });

  // Editable graph motif: a compact grid of connected nodes.
  const xs = [844, 925, 1006, 1087, 1168];
  const ys = [172, 246, 320, 394, 468];
  for (let r = 0; r < ys.length; r++) {
    for (let c = 0; c < xs.length - 1; c++) {
      if ((r + c) % 4 !== 1) addLine(slide, `Network horizontal ${r}-${c}`, xs[c] + 8, ys[r] + 8, 65, 2, "#315273");
    }
  }
  for (let r = 0; r < ys.length - 1; r++) {
    for (let c = 0; c < xs.length; c++) {
      if ((r * 2 + c) % 3 !== 0) addLine(slide, `Network vertical ${r}-${c}`, xs[c] + 7, ys[r] + 9, 2, 56, "#315273");
    }
  }
  const nodeColors = [C.cyan, "#82D4DE", C.blue, "#D89A54", "#7BB99A"];
  for (let r = 0; r < ys.length; r++) for (let c = 0; c < xs.length; c++) {
    const size = ((r + c) % 3 === 0) ? 18 : 13;
    addShape(slide, `Connectivity node ${r}-${c}`, "ellipse",
      { left: xs[c] - size / 2, top: ys[r] - size / 2, width: size, height: size },
      nodeColors[(r * 3 + c) % nodeColors.length], { style: "solid", fill: C.navy, width: 2 });
  }
  addShape(slide, "Network focus ring", "ellipse", { left: 965, top: 280, width: 82, height: 82 }, "none", { style: "solid", fill: "#45728F", width: 1.5 });
  addShape(slide, "Network inner ring", "ellipse", { left: 981, top: 296, width: 50, height: 50 }, "none", { style: "solid", fill: "#45728F", width: 1 });
  setNotes(slide,
    ["Introduce the paired prediction task: ADHD diagnosis and recorded sex are modeled together from functional connectivity and metadata."],
    ["Dataset and task: WiDS Datathon 2025, Predicting ADHD and Sex from Brain Connectivity (Kaggle competition page).", "Student details supplied for this course project."]);
}

// Slide 2 — transparent project contribution and modality comparison.
{
  const slide = addBodySlide("A modality comparison motivates combined inputs", "The same development folds and weighted score compare metadata, connectivity, and combined features");
  addRound(slide, "Modality chart panel", 62, 164, 710, 486, C.white, C.line);
  addText(slide, "Modality chart heading", "Mean project score by feature set", { left: 88, top: 178, width: 650, height: 32 }, { pt: 17, color: C.ink, bold: true });
  const chart = slide.charts.add("bar", {
    position: { left: 93, top: 221, width: 635, height: 390 },
    categories: ["Metadata", "Connectivity", "Combined"],
    series: [{ name: "Mean CV project score", values: modalityScores, fill: C.blue }],
    hasLegend: false,
    dataLabels: { showValue: true, position: "outEnd", numberFormatCode: "0.000", textStyle: { fontSize: "13pt", typeface: FONT, color: C.ink } },
    xAxis: { textStyle: { fontSize: "14pt", typeface: FONT, color: C.ink } },
    yAxis: { min: 0, max: 1, majorUnit: 0.2, numberFormatCode: "0.0", textStyle: { fontSize: "11pt", typeface: FONT, color: C.muted }, majorGridlines: { style: "solid", fill: C.line, width: 1 } },
  });
  chart.series.getItemAt(0).apply({ name: "Mean CV project score", points: [
    { idx: 0, fill: C.cyan }, { idx: 1, fill: C.amber }, { idx: 2, fill: C.blue },
  ] });
  addRound(slide, "Contribution panel", 800, 164, 418, 486, C.navy, C.navy);
  addText(slide, "Contribution heading", "What this comparison shows", { left: 829, top: 196, width: 355, height: 38 }, { pt: 20, color: C.white, bold: true });
  const modalityLabels = ["Metadata-only logistic regression", "Connectivity-only logistic regression", "Combined logistic regression"];
  const facts = modalityRows.map((row, i) => [row[3].replace(" ± ", " +/- "), modalityLabels[i]]);
  let yy = 260;
  for (let i = 0; i < facts.length; i++) {
    addText(slide, `Modality score ${i + 1}`, facts[i][0], { left: 831, top: yy, width: 344, height: 34 }, { pt: 18, color: i === 2 ? "#91D5DC" : C.white, bold: true });
    addText(slide, `Modality label ${i + 1}`, facts[i][1], { left: 832, top: yy + 33, width: 344, height: 27 }, { pt: 11.5, color: "#C0CDDC" });
    yy += 80;
  }
  addLine(slide, "Contribution divider", 832, 507, 344, 1, "#38506D");
  addText(slide, "Contribution interpretation", "Combined inputs led these three logistic configurations on the shared folds. This is a validation result, not a biological explanation.", { left: 832, top: 523, width: 344, height: 82 }, { pt: 12, color: "#DCE6F1", valign: "top" });
  addFooter(slide, "Source: outputs/table1.csv and outputs/modality_ablation.csv; values are fold mean +/- sample SD.");
  setNotes(slide,
    ["The modality comparison is a project contribution: it makes the contribution of metadata and connectivity visible under one paired metric and common folds.", "The displayed three logistic rows are not a causal or biological explanation; they are results from this split and model family."],
    ["outputs/table1.csv: Logistic Regression (metadata), Logistic Regression (connectivity), and Logistic Regression (combined).", "outputs/modality_ablation.csv."]);
}

// Slide 3 — auditable methodology flow.
{
  const slide = addBodySlide("Methodology keeps evaluation separated from selection", "Participant-key joins, a protected holdout, shared folds, and fold-fitted preprocessing");
  const cards = [
    { n: "01", title: "Assemble data", body: "Join target, metadata, and connectome using participant_id. Keep IDs out of model features." },
    { n: "02", title: "Reserve holdout", body: "Stratify on the joint target labels. Seed 42; holdout stays out of all choices." },
    { n: "03", title: "Compare on shared folds", body: "Five stratified development folds are reused for every candidate." },
    { n: "04", title: "Fit transforms per fold", body: "Impute, encode, scale, variance-filter, and select features inside each pipeline." },
    { n: "05", title: "Select on development", body: "Compare traditional models and tune C on development folds only; no threshold tuning." },
    { n: "06", title: "Evaluate, then submit", body: "Score the fixed model on holdout once. Refit TRAIN_NEW for unlabeled TEST predictions." },
  ];
  const positions = [
    [67, 186], [449, 186], [831, 186],
    [831, 414], [449, 414], [67, 414],
  ];
  for (let i = 0; i < cards.length; i++) {
    const [x, y] = positions[i];
    addRound(slide, `Method card ${i + 1}`, x, y, 350, 184, C.white, C.line);
    addShape(slide, `Method step badge ${i + 1}`, "ellipse", { left: x + 20, top: y + 20, width: 45, height: 45 }, i < 3 ? C.softBlue : C.softCyan, NO_LINE);
    addText(slide, `Method step number ${i + 1}`, cards[i].n, { left: x + 22, top: y + 22, width: 41, height: 40 }, { pt: 11.5, color: i < 3 ? C.blue : C.cyan, bold: true, align: "center" });
    addText(slide, `Method title ${i + 1}`, cards[i].title, { left: x + 81, top: y + 20, width: 245, height: 45 }, { pt: 17, color: C.ink, bold: true });
    addText(slide, `Method body ${i + 1}`, cards[i].body, { left: x + 22, top: y + 82, width: 306, height: 82 }, { pt: 12, color: C.muted, valign: "top" });
  }
  addText(slide, "Method flow upper", "→", { left: 405, top: 248, width: 38, height: 40 }, { pt: 25, color: C.blue, bold: true, align: "center" });
  addText(slide, "Method flow upper second", "→", { left: 787, top: 248, width: 38, height: 40 }, { pt: 25, color: C.blue, bold: true, align: "center" });
  addText(slide, "Method flow down", "↓", { left: 982, top: 373, width: 48, height: 34 }, { pt: 24, color: C.blue, bold: true, align: "center" });
  addText(slide, "Method flow lower", "←", { left: 787, top: 476, width: 38, height: 40 }, { pt: 25, color: C.blue, bold: true, align: "center" });
  addText(slide, "Method flow lower second", "←", { left: 405, top: 476, width: 38, height: 40 }, { pt: 25, color: C.blue, bold: true, align: "center" });
  addFooter(slide, "Source: src/phase2_preprocessing_eda.py, src/modeling.py, and outputs/model_run.json.");
  setNotes(slide,
    ["Explain that participant_id is the join key and remains a side identifier, never a predictor.", "Point out that every learned preprocessing step lives inside the estimator pipeline. The holdout is not used until the selected configuration is fixed."],
    ["src/phase2_preprocessing_eda.py: saved joint-label-stratified split and ID-validated merges.", "src/modeling.py: shared folds, fold-local pipelines, development tuning, one-time holdout scoring, and final TRAIN_NEW refit."]);
}

// Slide 4 — complete Table 1, sourced directly from CSV.
{
  const slide = addBodySlide("Table 1 | Cross-validation model comparison", "Mean +/- sample standard deviation across five shared development folds");
  const values = [["Model", "ADHD F1\n(weighted)", "Sex F1\n(weighted)", "Project\nscore", "ADHD\naccuracy", "Sex\naccuracy"], ...modelRows.map(row => row.map(value => value.replaceAll(" ± ", " +/- ")))];
  const table = slide.tables.add({
    rows: values.length, columns: values[0].length,
    left: 58, top: 168, width: 1164, height: 390,
    columnWidths: [336, 166, 166, 166, 165, 165], values,
  });
  table.styleOptions = { headerRow: true, bandedRows: true };
  table.borders.assign({ style: "solid", fill: C.line, width: 1 });
  for (let r = 0; r < values.length; r++) {
    for (let c = 0; c < values[0].length; c++) {
      const cell = table.getCell(r, c);
      cell.fill = r === 0 ? C.navy : (r === values.length - 1 ? C.softAmber : (r % 2 === 0 ? "#F5F8FB" : C.white));
      cell.text.style = {
        typeface: FONT, fontSize: r === 0 ? "12pt" : "11.5pt",
        color: r === 0 ? C.white : C.ink,
        bold: r === 0 || r === values.length - 1,
        alignment: c === 0 ? "left" : "center", verticalAlignment: "middle", insets: 3,
      };
    }
  }
  table.rows[0].height = 38;
  for (let r = 1; r < values.length; r++) table.rows[r].height = 31.7;
  addText(slide, "Table 1 definition", "Project score = mean of the two target-specific F1 scores, each weighted 2 when the true label pair is (ADHD=1, Sex_F=1), otherwise 1.", { left: 66, top: 612, width: 1147, height: 42 }, { pt: 10, color: C.muted, valign: "top" });
  addFooter(slide, "Source: outputs/table1.csv; final row is the selected tuned combined logistic model.");
  setNotes(slide,
    ["Read the project-score column as the selection metric; accuracy is reported separately for context.", "The selected final row has a mean project score of 0.695 +/- 0.017. Its hyperparameter selection used development folds, so this CV estimate is selection-affected; see the limitations slide."],
    ["outputs/table1.csv; source values are read directly by src/build_slides.mjs.", "Official weight rule recorded in docs/dataset_inspection.md and implemented in src/modeling.py."]);
}

// Slide 5 — limitations and next improvements, six items maximum.
{
  const slide = addBodySlide("What to improve before making stronger claims", "The scores are useful project evidence; they do not establish clinical validity or transportability");
  const items = [
    ["Holdout scope", "The random within-training holdout does not test generalization across site or year shift."],
    ["Selection-affected CV", "C was selected using three shared development folds before the final five-fold score was reported; nested CV would be more conservative."],
    ["Questionnaire proxies", "SDQ measures may be close proxies for diagnosis. Repeat an ablation without target-proximal questionnaire fields."],
    ["Uneven target scores", "Sex_F weighted F1 is lower than ADHD weighted F1 on the holdout; inspect errors by subgroup and calibrate."],
    ["External evidence", "Use a site/year-aware split and external cohort only when rules and data access allow."],
    ["Clinical interpretation", "Do not infer biological mechanism or clinical utility from these competition labels and this split."],
  ];
  const xy = [[66, 174], [658, 174], [66, 329], [658, 329], [66, 484], [658, 484]];
  for (let i = 0; i < items.length; i++) {
    const [x, y] = xy[i];
    addRound(slide, `Improvement card ${i + 1}`, x, y, 556, 132, C.white, C.line);
    addShape(slide, `Improvement bullet ${i + 1}`, "ellipse", { left: x + 20, top: y + 26, width: 12, height: 12 }, i === 1 ? C.amber : C.blue, NO_LINE);
    addText(slide, `Improvement heading ${i + 1}`, items[i][0], { left: x + 48, top: y + 18, width: 482, height: 30 }, { pt: 15.5, color: C.ink, bold: true });
    addText(slide, `Improvement text ${i + 1}`, items[i][1], { left: x + 48, top: y + 52, width: 482, height: 62 }, { pt: 11.5, color: C.muted, valign: "top" });
  }
  addFooter(slide, "Limitations follow the random holdout design, observed site/year shift, and development-only tuning record.");
  setNotes(slide,
    ["Be explicit that the selected-model CV value overlaps development hyperparameter selection and should not be presented as an unbiased nested-CV estimate.", "The protected holdout was still isolated from all tuning; the holdout score remains a separate one-time evaluation on a random within-training split."],
    ["outputs/run_log.txt and outputs/model_run.json.", "docs/preprocessing_and_eda.md: observed site/year differences and target-proximal questionnaire fields."]);
}

// Slide 6 — final held-out metrics and confusion matrices.
{
  const slide = addBodySlide("Table 2 | Held-out evaluation and error patterns", "Final model scored once on the protected holdout; confusion-matrix rows are actual classes and columns are predicted");
  const metrics = [
    ["Project score", "Project Score", C.softBlue, C.blue],
    ["ADHD weighted F1", "ADHD F1 (weighted)", C.softCyan, C.cyan],
    ["Sex weighted F1", "Sex F1 (weighted)", C.softAmber, C.amber],
    ["ADHD accuracy", "ADHD Accuracy", "#EDF3F7", C.ink],
    ["Sex accuracy", "Sex Accuracy", "#EDF3F7", C.ink],
  ];
  const mx = [64, 298, 532, 766, 1000];
  for (let i = 0; i < metrics.length; i++) {
    const [label, key, tint, accent] = metrics[i];
    addRound(slide, `Holdout metric ${i + 1}`, mx[i], 164, 216, 92, C.white, C.line);
    addText(slide, `Holdout metric label ${i + 1}`, label, { left: mx[i] + 13, top: 174, width: 190, height: 27 }, { pt: 10.5, color: C.muted, bold: true });
    addText(slide, `Holdout metric value ${i + 1}`, Number(table2[key]).toFixed(3), { left: mx[i] + 13, top: 204, width: 190, height: 39 }, { pt: 22, color: accent, bold: true });
    addLine(slide, `Holdout metric tint ${i + 1}`, mx[i] + 13, 248, 190, 4, tint);
  }
  addRound(slide, "ADHD confusion panel", 95, 291, 510, 326, C.white, C.line);
  addRound(slide, "Sex confusion panel", 675, 291, 510, 326, C.white, C.line);
  function matrixPanel(x, title, matrix) {
    addText(slide, `${title} title`, title, { left: x + 28, top: 310, width: 448, height: 34 }, { pt: 18, color: C.ink, bold: true, align: "center" });
    addText(slide, `${title} predicted label`, "Predicted class", { left: x + 176, top: 349, width: 242, height: 24 }, { pt: 10.5, color: C.muted, align: "center" });
    addText(slide, `${title} col zero`, "0", { left: x + 258, top: 370, width: 88, height: 24 }, { pt: 12, color: C.ink, bold: true, align: "center" });
    addText(slide, `${title} col one`, "1", { left: x + 354, top: 370, width: 88, height: 24 }, { pt: 12, color: C.ink, bold: true, align: "center" });
    addText(slide, `${title} actual zero`, "Actual 0", { left: x + 30, top: 421, width: 100, height: 32 }, { pt: 12, color: C.muted, bold: true, align: "center" });
    addText(slide, `${title} actual one`, "Actual 1", { left: x + 30, top: 515, width: 100, height: 32 }, { pt: 12, color: C.muted, bold: true, align: "center" });
    const cellX = [x + 151, x + 247], cellY = [398, 492];
    for (let r = 0; r < 2; r++) for (let c = 0; c < 2; c++) {
      const good = r === c;
      addRound(slide, `${title} cell ${r}${c}`, cellX[c], cellY[r], 88, 78, good ? C.softBlue : C.softAmber, good ? "#C9D9F7" : "#F0D6B9", "rect");
      addText(slide, `${title} count ${r}${c}`, String(matrix[r][c]), { left: cellX[c], top: cellY[r] + 8, width: 88, height: 60 }, { pt: 24, color: C.ink, bold: true, align: "center" });
    }
    addText(slide, `${title} interpretation`, "Diagonal = correct; off-diagonal = errors", { left: x + 144, top: 585, width: 296, height: 22 }, { pt: 9.5, color: C.muted, align: "center" });
  }
  matrixPanel(95, "ADHD_Outcome", table2["ADHD confusion matrix"]);
  matrixPanel(675, "Sex_F", table2["Sex confusion matrix"]);
  addFooter(slide, "Source: outputs/table2.json; holdout metrics are rounded to three decimals.");
  setNotes(slide,
    ["ADHD had weighted F1 0.788 on the protected holdout, compared with 0.606 for Sex_F; accuracy is shown separately.", "The matrices use class order 0, 1 on both axes. The held-out result was not used to change the model."],
    ["outputs/table2.json and outputs/model_run.json."]);
}

if (presentation.slides.items.length !== 6) throw new Error(`Expected six slides, got ${presentation.slides.items.length}`);

const buildDir = path.join(ROOT, ".presentation-build");
await fs.mkdir(buildDir, { recursive: true });
const candidate = path.join(buildDir, "candidate.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidate);
// Apply the chosen deck font to the native chart's embedded worksheet cells too.
const patchWorkbookScript = String.raw`import io, os, sys, zipfile
from copy import copy
from openpyxl import load_workbook
src = sys.argv[1]
tmp = src + '.fontfix'
with zipfile.ZipFile(src, 'r') as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename.startswith('ppt/slides/charts/embeddings/') and item.filename.endswith('.xlsx'):
            workbook = load_workbook(io.BytesIO(data))
            for sheet in workbook.worksheets:
                for row in sheet.iter_rows():
                    for cell in row:
                        if cell.value is not None:
                            updated = copy(cell.font)
                            updated.name = 'Arial'
                            cell.font = updated
            output = io.BytesIO()
            workbook.save(output)
            data = output.getvalue()
        zout.writestr(item, data)
os.replace(tmp, src)
`;
const patched = spawnSync(path.join(RUNTIME, "python/python.exe"), ["-c", patchWorkbookScript, candidate], { encoding: "utf8" });
if (patched.status !== 0) throw new Error(`Embedded chart workbook font update failed: ${patched.stderr}`);
for (const [index, slide] of presentation.slides.items.entries()) {
  const blob = await presentation.export({ slide, format: "png", scale: 1 });
  await fs.writeFile(path.join(buildDir, `slide-${String(index + 1).padStart(2, "0")}.png`), new Uint8Array(await blob.arrayBuffer()));
}
const montage = await presentation.export({ format: "webp", montage: true, scale: 0.5 });
await fs.writeFile(path.join(buildDir, "deck-montage.webp"), new Uint8Array(await montage.arrayBuffer()));

const finalPptx = path.join(ROOT, "CS24B1032_slides.pptx");
const validationWorkspace = await fs.mkdtemp(path.join(os.tmpdir(), "cs24b1032-presentation-"));
const validationCandidate = path.join(validationWorkspace, "candidate.pptx");
const validatedPptx = path.join(validationWorkspace, "presentation-output", "CS24B1032_slides.pptx");
const validationReceipt = path.join(validationWorkspace, "private", "slides-validation.json");
await fs.copyFile(candidate, validationCandidate);
await fs.mkdir(path.dirname(validatedPptx), { recursive: true });
await fs.mkdir(path.dirname(validationReceipt), { recursive: true });
const result = await finalizePresentation({
  requestedContentSlideCount: 5,
  maxTotalSlideCount: 7,
  requiredNativeTableOwnerSlides: [4],
  requiredNativeChartOwnerSlides: [2],
  workspaceDir: validationWorkspace,
  candidatePath: validationCandidate,
  finalPath: validatedPptx,
  pythonExecutable: path.join(RUNTIME, "python/python.exe"),
  integrityValidatorPath: path.join(SKILL, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(SKILL, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--cover-role", "cover", "--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry", "--require-native-table-slide", "4"],
  fontPolicy,
  verifyArtifactToolImport: true,
  receiptPath: validationReceipt,
});
await fs.writeFile(path.join(buildDir, "finalizer-result.json"), JSON.stringify(result, null, 2));
await fs.copyFile(validatedPptx, finalPptx);

const imported = await PresentationFile.importPptx(await FileBlob.load(finalPptx));
for (const [file, weight] of [["arial.ttf", 400], ["arialbd.ttf", 700]]) {
  registerPdfFontFace({ family: FONT, source: new Uint8Array(await fs.readFile(`C:/Windows/Fonts/${file}`)), weight, style: "normal" });
}
const pdf = await imported.export({ format: "pdf" });
await fs.writeFile(path.join(ROOT, "CS24B1032_slides.pdf"), new Uint8Array(await pdf.arrayBuffer()));
const deckInspect = await imported.inspect({ select: "$.slides[*]", include: ["id", "elements.id", "elements.kind", "elements.text"] });
await fs.writeFile(path.join(buildDir, "deck-inspect.json"), JSON.stringify(deckInspect, null, 2));
console.log(JSON.stringify({ pptx: finalPptx, pdf: path.join(ROOT, "CS24B1032_slides.pdf"), slides: imported.slides.items.length, font: FONT }, null, 2));
