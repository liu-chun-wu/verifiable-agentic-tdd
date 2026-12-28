// Builds doc/final-presentation/Group_5_Slides.pptx (final presentation, 12 minutes).
// Style: doc/presentation-style-guide.md (one light theme; Arial, Consolas for code,
// Microsoft JhengHei for Chinese; orange = human, green = ECC, blue = project checks;
// speaker notes are the Traditional Chinese script of final-speech-zh.md).
// Run: NODE_PATH=<dir with pptxgenjs and jszip> node doc/final-presentation/build-slides.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const OUT = path.join(__dirname, "Group_5_Slides.pptx");
// Speaker notes: the "## N" sections of final-speech-zh.md, in slide order.
const NOTES = fs.readFileSync(path.join(__dirname, "final-speech-zh.md"), "utf8")
  .split(/^## \d+\s*$/m).slice(1).map((t) => t.trim());

const COL = {
  navy: "14213D", text: "1F2937", muted: "5B6472", line: "D0D7DE", white: "FFFFFF",
  humanLine: "B35F00", humanFill: "F7EDE2",
  eccLine: "2E7D32", eccFill: "E6F2E7",
  projLine: "1F5FBF", projFill: "E8EFFB",
  red: "B42318", redFill: "FDECEA", green: "1E7B34", greenFill: "E7F4EA",
  codeFill: "F6F8FA", grayFill: "F3F4F6",
};
const FONT = "Arial";
const CODE = "Consolas";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.author = "Group 5";
pres.title = "Verifiable Agentic TDD: A Case Study on NoteGenius";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: COL.white },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.8,
      fontFace: FONT, fontSize: 30, bold: true, color: COL.navy, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "Verifiable Agentic TDD · Group 5", options: { x: 0.6, y: 7.0, w: 6, h: 0.3,
      fontFace: FONT, fontSize: 10, color: COL.muted, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 10, color: COL.muted, align: "right" },
});
pres.defineSlideMaster({ title: "TITLE", background: { color: COL.white }, objects: [] });

let n = 0;
function newSlide(title, master = "CONTENT") {
  const s = pres.addSlide({ masterName: master });
  if (title) s.addText(title, { placeholder: "title" });
  s.addNotes(NOTES[n]);
  n += 1;
  return s;
}
function box(s, x, y, w, h, line, fill, name) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08,
    line: { color: line, width: 1.25 }, fill: { color: fill }, objectName: name });
}
function text(s, t, o) {
  s.addText(t, Object.assign({ isTextBox: true, fontFace: FONT, color: COL.text, margin: 0.08, valign: "top" }, o));
}
function bullets(items, size = 16, color = COL.text) {
  return items.map((t, i) => ({ text: t, options: { bullet: { indent: 16 }, fontSize: size, color,
    paraSpaceAfter: 6, breakLine: i < items.length - 1 } }));
}
function code(s, label, lines, x, y, w, h, labelColor = COL.navy, size = 12) {
  text(s, label, { x, y, w, h: 0.4, fontSize: 15, bold: true, color: labelColor, margin: 0 });
  box(s, x, y + 0.45, w, h - 0.45, COL.line, COL.codeFill, label);
  text(s, lines.join("\n"), { x: x + 0.05, y: y + 0.5, w: w - 0.1, h: h - 0.55, fontFace: CODE,
    fontSize: size, color: "1F2328" });
}

// 1. Title
{
  const s = newSlide(null, "TITLE");
  text(s, "Verifiable Agentic TDD", { x: 0.8, y: 1.7, w: 11.7, h: 1.0, fontSize: 44, bold: true, color: COL.navy });
  text(s, "A Case Study on NoteGenius", { x: 0.8, y: 2.7, w: 11.7, h: 0.7, fontSize: 26, color: COL.muted });
  text(s, "Can a human verify that an AI agent really wrote the tests first?",
    { x: 0.8, y: 3.6, w: 11.7, h: 0.6, fontSize: 20, italic: true, color: COL.projLine });
  box(s, 0.8, 4.7, 7.2, 1.35, COL.line, COL.grayFill, "Team");
  text(s, [
    { text: "Group 5 · 劉俊吾 (A151501)", options: { fontSize: 18, bold: true, breakLine: true } },
    { text: "Category 3: Test-Driven Development, AI-assisted testing theme", options: { fontSize: 15, breakLine: true } },
    { text: "Software Testing Final Project · December 2026", options: { fontSize: 15, color: COL.muted } },
  ], { x: 1.0, y: 4.82, w: 6.9, h: 1.15, paraSpaceAfter: 4 });
}

// 2. Problem
{
  const s = newSlide("An agent says it did TDD. Can anyone check?");
  box(s, 0.6, 1.45, 5.9, 3.45, COL.line, COL.white, "NoteGenius");
  text(s, "NoteGenius: no tests, real ownership bugs", { x: 0.8, y: 1.6, w: 5.5, h: 0.5, fontSize: 18, bold: true, color: COL.navy });
  text(s, bullets([
    "Another user could read, replace, and delete your note images",
    "One PATCH could give your note to another user",
    "A note could sit under another user's note, or in a loop",
    "Confirmed by probes on the original code before each slice",
  ], 17), { x: 0.8, y: 2.2, w: 5.5, h: 2.6 });
  box(s, 6.85, 1.45, 5.85, 3.45, COL.line, COL.white, "Agent claims");
  text(s, "Agent TDD claims are hard to verify", { x: 7.05, y: 1.6, w: 5.5, h: 0.5, fontSize: 18, bold: true, color: COL.navy });
  text(s, bullets([
    "Pilot-01: the agent's own log read RED → GREEN",
    "File snapshots: only 1 of 7 tests failed before the fix",
    "The final diff looks the same either way",
    "Passing tests can still miss requirements",
  ], 17), { x: 7.05, y: 2.2, w: 5.5, h: 2.6 });
  box(s, 0.6, 5.2, 12.1, 1.15, COL.projLine, COL.projFill, "Question");
  text(s, [
    { text: "Research question  ", options: { bold: true, color: COL.projLine } },
    { text: "Can a human verify an agent's TDD process and the adequacy of its tests from preserved evidence?" },
  ], { x: 0.85, y: 5.3, w: 11.6, h: 0.95, fontSize: 18, valign: "middle" });
}

// 3. Workflow
{
  const s = newSlide("The workflow: the agent works in between two human gates");
  const steps = [
    ["1 · Specify", "Specification and hidden reference", "human"],
    ["2 · Agentic TDD", "Tests for all requirements, a RED for each, then minimal code", "ecc"],
    ["3 · Check RED gate", "tdd-check.py rebuilds every RED from file snapshots", "proj"],
    ["4 · Hidden reference", "Reference tests, coverage, diff coverage, before the push", "proj"],
    ["5 · PR and CI", "Tests, coverage, mutation; two ECC reviewers comment", "proj"],
    ["6 · Decide and merge", "A disposition for every finding; accept or retry", "human"],
  ];
  const role = { human: [COL.humanLine, COL.humanFill], ecc: [COL.eccLine, COL.eccFill], proj: [COL.projLine, COL.projFill] };
  const w = 1.75, gap = 0.32;
  steps.forEach(([t, d, r], i) => {
    const x = 0.6 + i * (w + gap);
    box(s, x, 1.5, w, 2.15, role[r][0], role[r][1], t);
    text(s, t, { x: x + 0.05, y: 1.58, w: w - 0.1, h: 0.75, fontSize: 16, bold: true, color: role[r][0] });
    text(s, d, { x: x + 0.05, y: 2.33, w: w - 0.1, h: 1.3, fontSize: 14 });
    if (i < steps.length - 1) {
      s.addShape(pres.shapes.LINE, { x: x + w + 0.04, y: 2.58, w: gap - 0.08, h: 0,
        line: { color: COL.muted, width: 1.5, endArrowType: "triangle" } });
    }
  });
  [["Human", COL.humanLine, COL.humanFill], ["ECC component", COL.eccLine, COL.eccFill], ["Project check", COL.projLine, COL.projFill]]
    .forEach(([t, l, f], i) => {
      box(s, 0.6 + i * 2.4, 3.92, 0.3, 0.3, l, f, "Legend " + t);
      text(s, t, { x: 1.0 + i * 2.4, y: 3.87, w: 1.9, h: 0.4, fontSize: 14, color: COL.muted, valign: "middle" });
    });
  const guards = [
    ["Reference stays hidden", "Read-deny rules, Bash sandbox, and a canary file check keep it from the agent"],
    ["Agent cannot push or merge", "It commits locally; the pipeline pushes; only the student merges"],
    ["No gate in between", "After launch, everything runs until the human decision"],
  ];
  guards.forEach(([t, d], i) => {
    const x = 0.6 + i * 4.1;
    box(s, x, 4.6, 3.9, 1.75, COL.line, COL.grayFill, t);
    text(s, t, { x: x + 0.1, y: 4.7, w: 3.7, h: 0.5, fontSize: 16, bold: true, color: COL.navy });
    text(s, d, { x: x + 0.1, y: 5.22, w: 3.7, h: 1.05, fontSize: 15 });
  });
}

// 4. ECC
{
  const s = newSlide("ECC: reused agent components, adapted to pytest");
  text(s, "ECC (github.com/affaan-m/ECC) is an open-source library of skills and agents for coding agents: 327 skills and 72 agents. We installed 4 of them in the project only, with no hooks.",
    { x: 0.6, y: 1.3, w: 12.1, h: 0.75, fontSize: 15, color: COL.muted });
  const cards = [
    ["tdd-workflow (skill)", "Test-first procedure; our revision adds the RED gate: no code change without an observed failing test"],
    ["verification-loop (skill)", "Django check, tests with coverage, and a diff review before the agent reports"],
    ["code-reviewer (agent)", "Reviews each PR in CI from a read-only packet and posts one comment"],
    ["pr-test-analyzer (agent)", "Reviews test quality and the recorded RED/GREEN evidence"],
  ];
  cards.forEach(([t, d], i) => {
    const x = 0.6 + (i % 2) * 4.05, y = 2.25 + Math.floor(i / 2) * 2.05;
    box(s, x, y, 3.85, 1.85, COL.eccLine, COL.eccFill, t);
    text(s, t, { x: x + 0.1, y: y + 0.1, w: 3.65, h: 0.5, fontSize: 17, bold: true, color: COL.eccLine });
    text(s, d, { x: x + 0.1, y: y + 0.62, w: 3.65, h: 1.15, fontSize: 15 });
  });
  box(s, 8.9, 2.25, 3.8, 3.95, COL.line, COL.grayFill, "Runtime");
  text(s, "The agent", { x: 9.05, y: 2.35, w: 3.5, h: 0.5, fontSize: 17, bold: true, color: COL.navy });
  text(s, bullets([
    "Claude Code, claude-opus-5-5, effort high",
    "Tools: Bash, Read, Edit, Write, Skill",
    "90-minute limit, $30 cap",
    "Per slice: 4.5–5.5 minutes, $1.60–$2.07",
  ], 15), { x: 9.05, y: 2.9, w: 3.55, h: 3.2 });
}

// 5. Test strategy
{
  const s = newSlide("Test strategy: partitions, boundaries, a decision table");
  const colW = 3.9;
  // S1
  box(s, 0.6, 1.4, colW, 3.95, COL.projLine, COL.white, "S1 partitions");
  text(s, "S1 · the parent value", { x: 0.75, y: 1.5, w: colW - 0.3, h: 0.45, fontSize: 16, bold: true, color: COL.projLine });
  text(s, [
    { text: "Valid: ", options: { bold: true, color: COL.green } },
    { text: "absent, null, own note", options: { breakLine: true } },
    { text: "Invalid: ", options: { bold: true, color: COL.red } },
    { text: "another user's note, missing id, the note itself, a descendant", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "Boundary: loop length", options: { bold: true, breakLine: true } },
    { text: "1 self · 2 child · 3 grandchild · 4 great-grandchild; just outside: sibling, grandparent" },
  ], { x: 0.75, y: 2.0, w: colW - 0.3, h: 3.25, fontSize: 15 });
  // S2 decision table
  const x2 = 0.6 + colW + 0.2;
  box(s, x2, 1.4, colW, 3.95, COL.projLine, COL.white, "S2 decision table");
  text(s, "S2 · caller × operation", { x: x2 + 0.15, y: 1.5, w: colW - 0.3, h: 0.45, fontSize: 16, bold: true, color: COL.projLine });
  const hdr = ["", "List", "Get", "Edit", "Delete"].map(t => ({ text: t, options: { bold: true, fill: { color: COL.grayFill } } }));
  const fix = (t) => ({ text: t, options: { bold: true, color: COL.red, fill: { color: COL.redFill } } });
  const rows = [hdr,
    [{ text: "Logged out", options: { bold: true } }, "403", "403", "403", "403"],
    [{ text: "Owner", options: { bold: true } }, "200", "200", "200", "204"],
    [{ text: "Other user", options: { bold: true } }, fix("own only"), fix("404"), fix("404"), fix("404")],
  ];
  s.addTable(rows, { x: x2 + 0.15, y: 2.05, w: colW - 0.3, colW: [1.0, 0.95, 0.5, 0.5, 0.65], fontFace: FONT, fontSize: 12,
    color: COL.text, border: { type: "solid", pt: 0.75, color: COL.line }, rowH: 0.42, valign: "middle", margin: 0.04 });
  text(s, "Red cells were wrong before S2 (200 or 204). A missing id must give the same 404 body as another user's image.",
    { x: x2 + 0.15, y: 3.95, w: colW - 0.3, h: 1.3, fontSize: 14, color: COL.muted });
  // S3
  const x3 = x2 + colW + 0.2;
  box(s, x3, 1.4, colW, 3.95, COL.projLine, COL.white, "S3 partitions");
  text(s, "S3 · the user value", { x: x3 + 0.15, y: 1.5, w: colW - 0.3, h: 0.45, fontSize: 16, bold: true, color: COL.projLine });
  text(s, [
    { text: "Own id → 201 / 200", options: { color: COL.green, bold: true, breakLine: true } },
    { text: "Another or a third user → 400, nothing changed", options: { color: COL.red, bold: true, breakLine: true } },
    { text: "Missing id → the same 400", options: { color: COL.red, bold: true, breakLine: true } },
    { text: "Absent, null, \"abc\" → 400 (as before)", options: { breakLine: true } },
    { text: "Another user's note → 404 (as before)", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "Boundary: missing id = larger than every existing id" },
  ], { x: x3 + 0.15, y: 2.0, w: colW - 0.3, h: 3.25, fontSize: 15, paraSpaceAfter: 6 });
  box(s, 0.6, 5.55, 12.1, 0.95, COL.line, COL.grayFill, "Oracles");
  text(s, [
    { text: "Oracles  ", options: { bold: true, color: COL.navy } },
    { text: "Every test checks status, response body, and stored state. 77 hidden reference tests use the same partitions." },
  ], { x: 0.8, y: 5.6, w: 11.7, h: 0.85, fontSize: 16, valign: "middle" });
}

// 6. TDD journey
{
  const s = newSlide("Tests first, then a few lines of code");
  s.addChart(pres.charts.BAR, [
    { name: "Test lines", labels: ["Upstream", "Setup", "S1", "S2", "S3", "Refactor"], values: [0, 77, 605, 1091, 1552, 1552] },
    { name: "Production lines added", labels: ["Upstream", "Setup", "S1", "S2", "S3", "Refactor"], values: [0, 1, 25, 31, 35, 42] },
  ], { x: 0.6, y: 1.35, w: 6.9, h: 5.4, barDir: "col", barGapWidthPct: 60,
    chartColors: [COL.projLine, COL.humanLine], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFontSize: 11, dataLabelFontFace: FONT, dataLabelColor: COL.text,
    showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: FONT,
    catAxisLabelFontSize: 12, catAxisLabelFontFace: FONT, catAxisLabelColor: COL.text,
    valAxisLabelFontSize: 11, valAxisLabelFontFace: FONT, valAxisLabelColor: COL.muted,
    valGridLine: { color: "E5E7EB", size: 0.5 }, catGridLine: { style: "none" },
    showTitle: true, title: "Cumulative lines on main", titleFontSize: 14, titleFontFace: FONT, titleColor: COL.navy });
  // Session timelines
  const x0 = 7.95, tw = 4.6, total = 5.6; // minutes on the scale
  text(s, "Inside each agent session (minutes)", { x: x0, y: 1.4, w: 4.75, h: 0.45, fontSize: 15, bold: true, color: COL.navy, margin: 0 });
  const sess = [
    ["S1", 1.2, [1.52, 2.08], 3.05, 5.23],
    ["S2", 1.5, [1.68, 2.22], 2.95, 5.52],
    ["S3", 1.27, [1.45, 1.88], 2.6, 4.55],
  ];
  const X = (m) => x0 + 0.45 + (m / total) * (tw - 0.45);
  sess.forEach(([name, tests, red, edit, end], i) => {
    const y = 2.1 + i * 0.95;
    text(s, name, { x: x0, y: y - 0.02, w: 0.45, h: 0.4, fontSize: 14, bold: true, margin: 0, valign: "middle" });
    s.addShape(pres.shapes.RECTANGLE, { x: X(0), y, w: X(tests) - X(0), h: 0.36, fill: { color: "9CA3AF" }, line: { color: "9CA3AF" }, objectName: name + " tests" });
    s.addShape(pres.shapes.RECTANGLE, { x: X(red[0]), y, w: X(red[1]) - X(red[0]), h: 0.36, fill: { color: COL.red }, line: { color: COL.red }, objectName: name + " RED" });
    s.addShape(pres.shapes.RECTANGLE, { x: X(edit), y: y - 0.06, w: 0.07, h: 0.48, fill: { color: COL.green }, line: { color: COL.green }, objectName: name + " edit" });
    s.addShape(pres.shapes.RECTANGLE, { x: X(edit) + 0.12, y: y + 0.08, w: X(end) - X(edit) - 0.12, h: 0.2, fill: { color: "D1D5DB" }, line: { color: "D1D5DB" }, objectName: name + " verify" });
  });
  [0, 1, 2, 3, 4, 5].forEach((m) => text(s, String(m), { x: X(m) - 0.2, y: 4.85, w: 0.4, h: 0.3, fontSize: 11, color: COL.muted, align: "center", margin: 0 }));
  const legend = [["9CA3AF", "Write all tests"], [COL.red, "RED gate"], [COL.green, "First code edit"], ["D1D5DB", "GREEN, verify, report"]];
  legend.forEach(([c, t], i) => {
    const lx = x0 + (i % 2) * 2.4, ly = 5.3 + Math.floor(i / 2) * 0.38;
    s.addShape(pres.shapes.RECTANGLE, { x: lx, y: ly + 0.08, w: 0.22, h: 0.22, fill: { color: c }, line: { color: c }, objectName: "Legend " + t });
    text(s, t, { x: lx + 0.3, y: ly, w: 2.0, h: 0.38, fontSize: 12, color: COL.muted, margin: 0, valign: "middle" });
  });
  text(s, "Every RED was recorded before the first code edit, confirmed from file snapshots.",
    { x: x0, y: 6.15, w: 4.75, h: 0.6, fontSize: 13, italic: true, color: COL.text, margin: 0 });
}

// 7. One recorded cycle + demo
{
  const s = newSlide("One TDD cycle from S3, as recorded");
  const w = 2.85, gap = 0.233, y = 1.35, h = 2.85;
  code(s, "1 · Original code", [
    "# NoteSerializer.get_fields",
    "fields['parent'].queryset = \\",
    "  Note.objects.filter(",
    "    user_id=user_id)",
    "return fields",
  ], 0.6, y, w, h);
  code(s, "2 · Test written first", [
    "r = owner_client.patch(",
    "  url(note),",
    "  {\"user\": other.pk})",
    "assert r.status_code == 400",
    "assert snapshot(note) \\",
    "  == before",
  ], 0.6 + (w + gap), y, w, h);
  code(s, "3 · RED, recorded", [
    "> assert r.status_code",
    "         == 400",
    "E assert 200 == 400",
    "FAILED test_r5_patch_",
    "  only_user_to_another_",
    "  user_returns_400...",
    "1 failed in 0.43s",
  ], 0.6 + 2 * (w + gap), y, w, h, COL.red);
  code(s, "4 · Fix, then GREEN", [
    "fields['user'].queryset = \\",
    "  User.objects.filter(",
    "    pk=user_id)",
    "return fields",
    "",
    "1 passed in 0.41s",
  ], 0.6 + 3 * (w + gap), y, w, h, COL.green);
  box(s, 0.6, 4.5, 12.1, 2.05, COL.projLine, COL.projFill, "Demo");
  text(s, "Live demo: replay the frozen S3 candidate, no AI service needed", { x: 0.8, y: 4.62, w: 11.7, h: 0.5, fontSize: 17, bold: true, color: COL.projLine });
  text(s, "$ operator/demo-replay.sh artifacts/slice-03/attempt-01 app01/tests/agent/slice_03",
    { x: 0.8, y: 5.2, w: 11.7, h: 0.45, fontFace: CODE, fontSize: 15 });
  text(s, "GREEN: 91 passed  →  fix reverted  →  RED: 8 failed, 28 passed (assert 200 == 400, assert 201 == 400)",
    { x: 0.8, y: 5.75, w: 11.7, h: 0.65, fontSize: 16 });
}

// 8. Results
{
  const s = newSlide("Three slices, three real defects fixed");
  const stats = [["27 / 27", "behavior tests failed before any code change"], ["77 / 77", "hidden reference tests pass"],
    ["48 / 49", "mutants killed in changed functions"], ["0 → 91", "tests on main of NoteGenius"]];
  stats.forEach(([v, l], i) => {
    const x = 0.6 + i * 3.08;
    box(s, x, 1.35, 2.88, 1.45, COL.line, COL.grayFill, v);
    text(s, v, { x: x + 0.1, y: 1.42, w: 2.68, h: 0.65, fontSize: 28, bold: true, color: COL.navy });
    text(s, l, { x: x + 0.1, y: 2.05, w: 2.68, h: 0.7, fontSize: 13, color: COL.muted });
  });
  const H = (t) => ({ text: t, options: { bold: true, color: COL.white, fill: { color: COL.navy } } });
  const L = (t) => ({ text: t, options: { bold: true } });
  const rows = [
    [H("Measure"), H("S1 · parent note"), H("S2 · note images"), H("S3 · note owner")],
    [L("Defect fixed"), "Cross-user parents, loops", "Other users' image access", "Moving a note to another user"],
    [L("Valid RED / behavior tests"), "10 / 10", "10 / 10", "7 / 7"],
    [L("Hidden reference"), "27 / 27", "28 / 28", "22 / 22"],
    [L("Mandatory rows matched"), "18 / 19", "19 / 19", "13 / 13"],
    [L("Mutation, changed functions"), "24 / 25", "5 / 5", "19 / 19"],
    [L("Agent session"), "5 min 14 s · $1.91", "5 min 31 s · $2.07", "4 min 33 s · $1.60"],
  ];
  s.addTable(rows, { x: 0.6, y: 3.05, w: 12.1, colW: [3.1, 3.0, 3.0, 3.0], fontFace: FONT, fontSize: 14,
    color: COL.text, border: { type: "solid", pt: 0.75, color: COL.line }, rowH: 0.5, valign: "middle", margin: 0.06 });
}

// 9. Refactoring
{
  const s = newSlide("Refactoring safely: 20 lines of dead checks removed");
  code(s, "Before: NoteViewSet (3 of its methods)", [
    "def perform_create(self, serializer):",
    "    if not user_id:",
    "        raise ValidationError('使用者未登入')",
    "    user = get_object_or_404(User, ...)",
    "    serializer.save(user=user)",
    "def perform_update(self, serializer):",
    "    if instance.user_id != user_id:",
    "        raise ValidationError(...)",
    "def perform_destroy(self, instance):",
    "    if instance.user_id != user_id:",
    "        raise ValidationError(...)",
  ], 0.6, 1.35, 5.3, 3.45, COL.navy, 13);
  code(s, "After", [
    "# Ownership is enforced twice:",
    "# get_queryset -> 404 for",
    "#   another user's note;",
    "# NoteSerializer accepts only",
    "#   the session user (400).",
    "def get_queryset(self): ...",
    "",
    "# default ModelViewSet methods",
  ], 6.15, 1.35, 3.25, 3.45, COL.green, 13);
  box(s, 9.65, 1.8, 3.05, 3.0, COL.projLine, COL.projFill, "Safety net");
  text(s, "Safety net", { x: 9.8, y: 1.88, w: 2.8, h: 0.45, fontSize: 17, bold: true, color: COL.projLine });
  text(s, bullets([
    "168 passed before and after: 91 tests + 77 reference tests",
    "Lines 143, 151, 157 were never executed",
    "Control: also deleting get_queryset fails 16 tests",
  ], 15), { x: 9.8, y: 2.35, w: 2.85, h: 2.4 });
  box(s, 0.6, 5.1, 12.1, 1.2, COL.line, COL.grayFill, "Why");
  text(s, "The agent never refactored: each slice was a few lines. The duplication only showed across slices, and the tests made deleting authorization code a one-run check (PR #17).",
    { x: 0.8, y: 5.15, w: 11.7, h: 1.1, fontSize: 16, valign: "middle" });
}

// 10. AI disclosure
{
  const s = newSlide("AI disclosure: what AI did, and how we checked it");
  const cols = [
    ["AI did", COL.eccLine, COL.eccFill, [
      "Claude Code agent wrote every test and fix in S1–S3",
      "Two Claude reviewers in CI raised 34 findings",
      "Claude Code as operator assistant drafted specifications, references (separate context), tools, the refactoring, and report drafts",
    ]],
    ["The student did", COL.humanLine, COL.humanFill, [
      "Chose scope and approved every specification",
      "Validated each hidden reference",
      "Approved prompts and launches",
      "Recorded a disposition for all 34 findings",
      "Merged every PR",
    ]],
    ["How we verified", COL.projLine, COL.projFill, [
      "RED rebuilt from file snapshots, not the agent's log",
      "Hidden reference the agent could not read",
      "Mutation testing of the changed code",
      "Reviewer claims checked against raw logs",
    ]],
  ];
  cols.forEach(([t, l, f, items], i) => {
    const x = 0.6 + i * 4.1;
    box(s, x, 1.4, 3.9, 3.6, l, f, t);
    text(s, t, { x: x + 0.12, y: 1.5, w: 3.66, h: 0.45, fontSize: 18, bold: true, color: l });
    text(s, bullets(items, 15), { x: x + 0.12, y: 2.0, w: 3.66, h: 2.9 });
  });
  box(s, 0.6, 5.2, 12.1, 1.2, COL.line, COL.codeFill, "Prompt");
  text(s, [
    { text: "Prompt that worked  ", options: { bold: true, fontFace: FONT, color: COL.navy } },
    { text: "\"No implementation change without an observed valid RED. A test that passes at the RED gate stops that requirement's cycle.\"",
      options: { fontFace: CODE } },
  ], { x: 0.8, y: 5.25, w: 11.7, h: 1.1, fontSize: 15, valign: "middle" });
}

// 11. Lessons and conclusion
{
  const s = newSlide("What we learned");
  box(s, 0.6, 1.4, 6.6, 3.4, COL.line, COL.white, "Hardest part");
  text(s, "Hardest part: evidence that cannot be faked or misread", { x: 0.75, y: 1.5, w: 6.3, h: 0.5, fontSize: 17, bold: true, color: COL.navy });
  text(s, bullets([
    "The agent tested after fixing (pilot-01) → RED gate",
    "Reviewers copied reference gaps (pilot-03) → isolated packet",
    "A mutation run tested unmutated code → fixed copy list",
    "The host clock ran backwards (S3) → explained from file times",
  ], 16), { x: 0.75, y: 2.05, w: 6.3, h: 2.65 });
  box(s, 7.45, 1.4, 5.25, 3.4, COL.line, COL.white, "Next");
  text(s, "Still open, and next steps", { x: 7.6, y: 1.5, w: 5.0, h: 0.5, fontSize: 17, bold: true, color: COL.navy });
  text(s, bullets([
    "Critical, reported: the users endpoint shows plain-text passwords to logged-out callers",
    "Image files under /media/ need a login check",
    "Make tdd-check.py reject runs that end before they start",
    "Repeat runs to measure variance",
  ], 15), { x: 7.6, y: 2.05, w: 4.95, h: 2.65 });
  box(s, 0.6, 5.1, 12.1, 1.25, COL.projLine, COL.projFill, "Answer");
  text(s, [
    { text: "Answer  ", options: { bold: true, color: COL.projLine } },
    { text: "Yes. With recorded evidence a human can verify agent TDD. The agent kept the RED gate every time, and independent checks still found the gaps it left." },
  ], { x: 0.8, y: 5.15, w: 11.7, h: 1.15, fontSize: 17, valign: "middle" });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  // Set the East Asian font slot to Microsoft JhengHei everywhere (style guide rule 2).
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  for (const name of Object.keys(zip.files)) {
    if (!/^ppt\/(slides\/slide\d+|slideLayouts\/slideLayout\d+|slideMasters\/slideMaster\d+|theme\/theme\d+)\.xml$/.test(name)) continue;
    let xml = await zip.file(name).async("string");
    xml = xml.replace(/<a:ea typeface="[^"]*"\s*\/>/g, '<a:ea typeface="Microsoft JhengHei"/>');
    xml = xml.replace(/<a:ea typeface=""\/>/g, '<a:ea typeface="Microsoft JhengHei"/>');
    zip.file(name, xml);
  }
  const clean = new JSZip(); // files only: folder entries break opening through cloud services
  for (const name of Object.keys(zip.files)) {
    if (!zip.files[name].dir) clean.file(name, await zip.file(name).async("nodebuffer"), { createFolders: false });
  }
  fs.writeFileSync(OUT, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("wrote", OUT, "slides:", n);
})();
