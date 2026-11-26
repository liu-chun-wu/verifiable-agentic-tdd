// Shared status logic for the overview (/) and the attempt dashboard (/a/<attempt>).
// Every function takes the attempt state from /api/state and a cursor time `c`
// (epoch seconds): only evidence at or before `c` counts. Infinity means "all of it".
"use strict";
const NG = (() => {
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (ch) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
  const pad = (n) => String(n).padStart(2, "0");
  function clock(t) {
    if (t == null || !isFinite(t)) return "--:--:--";
    const d = new Date(t * 1000);
    return pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes()) + ":" + pad(d.getUTCSeconds());
  }
  const day = (t) => new Date(t * 1000).toISOString().slice(0, 10);
  function dur(s) {
    if (s == null || !isFinite(s)) return "–";
    s = Math.max(0, Math.round(s));
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
    return h ? h + "h " + pad(m) + "m" : m ? m + "m " + pad(r) + "s" : r + "s";
  }
  function ago(s) {
    if (s == null || !isFinite(s)) return "–";
    if (s >= 86400) return Math.round(s / 86400) + " d";
    if (s >= 3600) return (s / 3600).toFixed(1) + " h";
    if (s >= 60) return Math.round(s / 60) + " min";
    return Math.max(0, Math.round(s)) + " s";
  }
  const money = (x) => x == null ? "–" : "$" + x.toFixed(2);
  const at = (t, c) => t != null && t <= c;

  // Pilot layout: the local flow the pilots followed (D23). Formal layout: decisions D30-D37.
  const STAGES = [["Specify", "Human"], ["Agentic TDD", "ECC skill"], ["Verify", "ECC skill"],
    ["Evaluate", "Project checks"], ["Review", "ECC agents, local packet"], ["Decide", "Human (optional, D23)"]];
  const FORMAL_STAGES = [["Specify", "Human"], ["Agentic TDD", "ECC skill, local commits"], ["Freeze", "Operator"],
    ["TDD check", "Project check"], ["Push & PR", "Operator pipeline"], ["CI", "Tests, mutation, ECC reviews"],
    ["Hidden answers", "Project check, local"], ["Decide & merge", "Human"]];
  // D45: the hidden-reference evaluation runs before the push; the PR carries the attempt-summary comment.
  const D45_STAGES = [["Specify", "Human"], ["Agentic TDD", "ECC skill, local commits"], ["Freeze", "Operator"],
    ["TDD check", "Project check"], ["Hidden answers", "Project check, local"], ["Push & PR", "Operator pipeline, summary"],
    ["CI", "Tests, mutation, ECC reviews"], ["Decide & merge", "Human"]];
  const isD45 = (data) => data.layout === "formal" && data.workflow === "formal-d45";
  const stagesFor = (data) => (data.layout !== "formal" ? STAGES : isD45(data) ? D45_STAGES : FORMAL_STAGES);
  const REVIEWERS = ["code-reviewer", "pr-test-analyzer"];
  const REVIEWER_TITLES = { "code-reviewer": "Code reviewer", "pr-test-analyzer": "Test-quality reviewer" };
  const reviewerTitle = (name) => REVIEWER_TITLES[name] || name;
  const reviewerRole = (data, name) => "ECC " + name + (data.layout === "formal" ? " · CI review of the PR" : " · local review packet");
  const EVAL_NAMES = [
    [/replay/, "Agent suite replayed on candidate"],
    [/reference-on-candidate/, "Hidden reference on candidate"],
    [/reference-on-(baseline|upstream)/, "Hidden reference on original code"],
    [/agent-tests-on-(baseline|upstream)/, "Agent tests on original code"],
    [/coverage-run/, "Coverage run (agent tests only)"],
  ];
  function evalName(name) {
    for (const [re, label] of EVAL_NAMES) if (re.test(name)) return label;
    return name.replace(/^\d+-/, "").replace(/-/g, " ");
  }

  // Cursor for "now": the server clock plus the time since the state was fetched.
  const liveNow = (data, fetchedAt) => data.now + (Date.now() - fetchedAt) / 1000;

  const visibleRecords = (data, c) => data.records.filter((r) => at(r.started, c));

  function sessionState(sess, c) {
    if (!sess || sess.start == null || !at(sess.start, c)) return "waiting";
    if (sess.end != null && at(sess.end, c)) return sess.result && sess.result.ok ? "done" : "failed";
    return "running";
  }

  function implPhase(data, c) {
    const sess = data.sessions.implementation, st = sessionState(sess, c);
    if (st === "waiting") return ["Waiting to start", "The operator launches the session with the approved prompt."];
    if (st === "done") return ["Finished", data.freeze && at(data.freeze.t, c)
      ? "Session complete; the operator has frozen the attempt."
      : "Waiting for the operator to freeze the attempt."];
    if (st === "failed") return ["Stopped with an error", sess.result ? sess.result.subtype : ""];
    const recs = visibleRecords(data, c);
    const running = recs.find((r) => r.running);
    if (running) return ["Running " + running.name, "Recorder is capturing a test command."];
    const skills = sess.skills.filter((k) => at(k.t, c));
    const verify = skills.find((k) => k.name === "verification-loop");
    const done = recs.filter((r) => !r.running);
    const last = done[done.length - 1];
    if (verify && (!last || last.kind === "verify" || verify.t > last.started))
      return ["Verification", "ECC skill verification-loop: checks, regression and coverage."];
    if (!last) return skills.some((k) => k.name === "tdd-workflow")
      ? ["Writing tests", "ECC skill tdd-workflow: one test per requirement, before any code."]
      : ["Reading the specification", "Preparing the TDD cycle."];
    if (last.kind === "red") return ["RED: recording failing tests", done.filter((r) => r.kind === "red").length + " RED records so far."];
    if (last.kind === "green") return ["GREEN: re-running tests after the change", done.filter((r) => r.kind === "green").length + " GREEN records so far."];
    if (last.kind === "regression") return ["Regression", "Running the existing suite after the change."];
    if (last.kind === "verify") return ["Verification", "ECC skill verification-loop."];
    return ["Working", last.name];
  }

  function reviewerPhase(data, name, c) {
    const r = data.sessions[name], st = sessionState(r, c), report = r && r.report;
    const formal = data.layout === "formal";
    if (st === "waiting") return formal ? ["Waiting for CI", "Runs in CI after the tests and mutation jobs, on every PR update."]
      : ["Waiting for the review packet", "Starts after the attempt is frozen."];
    if (st === "running") return [formal ? "Reviewing in CI" : "Reviewing the frozen packet", "Advisory only: read-only tools, cannot start new work."];
    if (st === "failed") return ["Stopped with an error", ""];
    return [report && report.verdict ? "Recommendation: " + report.verdict : "Report written", report ? report.summary : ""];
  }

  // Formal layout: one of done, active, wait, fail, pending per step of decision D33.
  function formalStates(data, c) {
    const s = data.sessions, implSt = sessionState(s.implementation, c), f = data.formal || {};
    const frozen = data.freeze && at(data.freeze.t, c);
    const check = f.tdd_check && at(f.tdd_check.t, c) ? f.tdd_check : null;
    const pub = f.publish && f.publish.url && at(f.publish.t, c) ? f.publish : null;
    const ci = f.ci, ciEnd = ci && ci.end != null && at(ci.end, c), ciStart = ci && at(ci.start, c);
    const ref = data.panels && data.panels.reference;
    const refDone = ref && ref.t != null && at(ref.t, c);
    const dec = data.decision, decided = dec && !dec.pending && at(dec.t, c);
    const head = [
      data.attempt.specification || implSt !== "waiting" ? "done" : "active",
      implSt === "waiting" ? (frozen || data.records.some((r) => at(r.started, c)) ? (frozen ? "done" : "active") : "pending")
        : implSt === "running" ? "active" : implSt === "failed" ? "fail" : "done",
      frozen ? "done" : implSt === "done" || implSt === "failed" ? "active" : "pending",
      check ? (check.verdict === "pass" ? "done" : "fail") : frozen ? "active" : "pending",
    ];
    const passed = check && check.verdict === "pass";
    if (isD45(data)) return head.concat([
      refDone ? "done" : passed ? "active" : "pending",
      pub ? "done" : refDone ? "active" : "pending",
      ciEnd ? (ci.conclusion === "success" ? "done" : "fail") : ciStart || pub ? "active" : "pending",
      decided ? "done" : ciEnd || (dec && at(dec.t, c)) ? "wait" : "pending",
    ]);
    return head.concat([
      pub ? "done" : passed ? "active" : "pending",
      ciEnd ? (ci.conclusion === "success" ? "done" : "fail") : ciStart ? "active" : pub ? "active" : "pending",
      refDone ? "done" : pub ? "active" : "pending",
      decided ? "done" : ciEnd || refDone || (dec && at(dec.t, c)) ? "wait" : "pending",
    ]);
  }

  // One of: done, active, wait (awaiting the human), pending — per workflow step.
  function stageStates(data, c) {
    if (data.layout === "formal") return formalStates(data, c);
    const s = data.sessions, impl = s.implementation;
    const implSt = sessionState(impl, c);
    const verifyAt = impl && impl.skills.find((k) => k.name === "verification-loop");
    const verifying = verifyAt && at(verifyAt.t, c);
    const revs = REVIEWERS.map((n) => sessionState(s[n], c));
    const evalEnd = Math.max(...data.evaluation.map((e) => e.finished || e.started), (data.mutation && data.mutation.t) || -Infinity);
    const evalStarted = (data.freeze && at(data.freeze.t, c)) || data.evaluation.some((e) => at(e.started, c));
    const evalDone = data.evaluation.length > 0 && at(evalEnd, c);
    const reviewStarted = revs.some((x) => x !== "waiting");
    const reviewDone = revs.every((x) => x === "done" || x === "failed");
    const dec = data.decision;
    const decided = dec && !dec.pending && at(dec.t, c);
    return [
      data.attempt.specification || implSt !== "waiting" ? "done" : "active",
      implSt === "waiting" ? "pending" : verifying || implSt !== "running" ? "done" : "active",
      implSt === "running" ? (verifying ? "active" : "pending") : implSt === "waiting" ? "pending" : "done",
      evalDone ? "done" : evalStarted ? "active" : "pending",
      reviewDone ? "done" : reviewStarted ? "active" : "pending",
      // Pilots end when both reviews are saved (D23); a human decision is optional for them.
      decided || reviewDone ? "done" : dec && at(dec.t, c) ? "wait" : "pending",
    ];
  }

  // The workflow step to report: the first one that is not done (or the last).
  function currentStage(data, c) {
    const st = stageStates(data, c);
    let i = st.findIndex((x) => x !== "done");
    if (i < 0) i = st.length - 1;
    return { index: i, name: stagesFor(data)[i][0], state: st[i], states: st };
  }

  function gateCheck(data, c) {
    const done = visibleRecords(data, c).filter((r) => !r.running);
    const reds = done.filter((r) => r.kind === "red");
    const issues = [];
    reds.filter((r) => r.impl_changed_from_baseline.length).forEach((r) =>
      issues.push(r.name + " ran after the implementation changed (" + r.impl_changed_from_baseline.join(", ") + ")"));
    done.filter((r) => r.kind === "green").forEach((g) => {
      if (!reds.some((r) => r.group === g.group && r.started < g.started)) issues.push(g.name + " has no earlier RED record");
    });
    done.forEach((r) => r.edits_during.filter((e) => e.role === "implementation").forEach((e) =>
      issues.push(e.path + " changed while " + r.name + " was running")));
    const firstImpl = done.find((r) => r.impl_changed_from_baseline.length);
    return { reds, issues, firstImpl, passedRed: reds.filter((r) => r.exit === 0) };
  }

  const findEval = (data, re) => data.evaluation.find((e) => re.test(e.name));
  const attemptTitle = (data) => [data.attempt.slice, data.attempt.id].filter(Boolean).join(" · ");

  return { esc, pad, clock, day, dur, ago, money, at, STAGES, FORMAL_STAGES, D45_STAGES, isD45, stagesFor, REVIEWERS, reviewerTitle, reviewerRole,
    evalName, liveNow, visibleRecords, sessionState, implPhase, reviewerPhase, stageStates, currentStage, gateCheck, findEval, attemptTitle };
})();
