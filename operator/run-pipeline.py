#!/usr/bin/env python3
"""Post-launch pipeline of one formal attempt in the order of decision D45 (guide F5, F6, G, I).

Usage:
  run-pipeline.py ATTEMPT_DIR --evidence-id ID --slice ID --attempt ID --start SHA \\
      --spec FILE --reference FILE [--properties FILE] --agent-tests DIR [--issue N] [--target MODULE]
      [--no-push]
  run-pipeline.py ATTEMPT_DIR --update-summary ci
  run-pipeline.py ATTEMPT_DIR --update-summary decision --decision TEXT

Steps, each skipped when its output already exists, so a rerun resumes after an interruption:
  1. freeze            operator/freeze-attempt.py (freeze-record.json)
  2. TDD check         operator/tdd-check.py; a failed RED gate stops the run here (tdd-check.json)
  3. hidden reference  operator/evaluate-attempt.sh with the examples and, if given, the properties;
                       includes agent-only and diff coverage (evaluation/reference-summary.json)
  4. publish           operator/publish-attempt.py: TDD-result commit, push, PR (publish-record.json);
                       --no-push stops after the commit (rehearsals)
  5. summary (open)    operator/post-attempt-summary.py --stage open
  6. CI                waits for the PR run of the TDD-result commit; saves ci/run-<id>.json
  7. artifacts         tests -> ci/tests/, mutation -> evaluation/07-mutation/, reviews -> review-<r>.md/.jsonl;
                       checks that each review comment equals its file (run-manifest.json "reviews")
  8. isolation         operator/check-review-isolation.py (review-isolation.json); a failure is a finding
  9. summary (ci)      operator/post-attempt-summary.py --stage ci
The requirement mapping (G2) and the mutation triage are operator work; after them, rerun with
--update-summary ci, and after the human decision with --update-summary decision.
A failing hidden-reference result never stops the pipeline (D45, rule 5).
NGTDD_WORKSPACE overrides the workspace path, as in the step tools.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

OP = Path(__file__).resolve().parent
WS = Path(os.environ.get("NGTDD_WORKSPACE", Path.home() / "ngtdd-workspace/NoteGenius"))
REVIEWERS = ["code-reviewer", "pr-test-analyzer"]
PR_URL = re.compile(r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)")


def step(name, done, *cmd, ok=(0,)):
    if done:
        print(f"== {name}: done, skipped")
        return 0
    print(f"== {name}: {' '.join(str(c) for c in cmd)}", flush=True)
    code = subprocess.run([str(c) for c in cmd]).returncode
    if code not in ok:
        sys.exit(f"{name} failed (exit {code})")
    return code


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed: {r.stderr}")
    return r.stdout


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def ci_steps(att):
    pub = load(att / "publish-record.json") or {}
    m = PR_URL.match(pub.get("pull_request_url") or "")
    if not m:
        sys.exit("no PR in publish-record.json")
    repo, number = m.groups()
    sha = pub["tdd_result_commit"]
    runs = []
    for _ in range(30):  # the run appears a few seconds after the push
        runs = json.loads(gh("run", "list", "-R", repo, "--commit", sha, "--event", "pull_request",
                             "--json", "databaseId,status", "--limit", "5"))
        if runs:
            break
        subprocess.run(["sleep", "10"])
    if not runs:
        sys.exit(f"no CI run found for {sha}")
    run_id = str(runs[0]["databaseId"])
    record = att / "ci" / f"run-{run_id}.json"
    if not record.exists():
        print(f"== CI: waiting for run {run_id}", flush=True)
        subprocess.run(["gh", "run", "watch", run_id, "-R", repo, "--interval", "30"], stdout=subprocess.DEVNULL)
        (att / "ci").mkdir(exist_ok=True)
        record.write_text(gh("run", "view", run_id, "-R", repo, "--json",
                             "databaseId,status,conclusion,headSha,event,createdAt,updatedAt,jobs,url"))
    else:
        print("== CI: done, skipped")
    targets = {"tests": att / "ci" / "tests", "mutation": att / "evaluation" / "07-mutation"}
    for name, dest in targets.items():
        if not dest.exists():
            print(f"== artifact {name} -> {dest.relative_to(att)}")
            gh("run", "download", run_id, "-R", repo, "-n", name, "-D", str(dest))
    for r in REVIEWERS:
        if not (att / f"review-{r}.md").exists():
            with tempfile.TemporaryDirectory() as tmp:
                gh("run", "download", run_id, "-R", repo, "-n", f"review-{r}", "-D", tmp)
                shutil.move(Path(tmp) / "review.md", att / f"review-{r}.md")
                shutil.move(Path(tmp) / "review.jsonl", att / f"review-{r}.jsonl")
            print(f"== artifact review-{r} -> review-{r}.md, review-{r}.jsonl")
    comments = json.loads(gh("api", f"repos/{repo}/issues/{number}/comments?per_page=100", "--paginate"))
    equal = {}
    for r in REVIEWERS:
        c = next((c for c in comments if (c.get("body") or "").startswith(f"**{r}**") and sha in c["body"].splitlines()[0]), None)
        equal[r] = bool(c) and c["body"].split("\n", 1)[1].strip() == (att / f"review-{r}.md").read_text().strip()
        equal[r + "_url"] = c["html_url"] if c else None
    manifest = att / "run-manifest.json"
    m = load(manifest) or {}
    m.setdefault("reviews", {})["comments_verified_equal_to_files"] = all(equal[r] for r in REVIEWERS)
    m["reviews"]["comment_urls"] = {r: equal[r + "_url"] for r in REVIEWERS}
    m.setdefault("ci", {}).update({"run": f"ci/{record.name}", "conclusion": load(record).get("conclusion"),
                                   "pull_request_url": pub["pull_request_url"]})
    manifest.write_text(json.dumps(m, indent=2) + "\n")
    print(f"== review comments equal to files: {equal['code-reviewer']}, {equal['pr-test-analyzer']}")
    code = subprocess.run([sys.executable, OP / "check-review-isolation.py", att]).returncode
    if code:
        print("!! review isolation check failed: record it as a finding against the review (D45)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("attempt_dir", type=Path)
    ap.add_argument("--evidence-id"), ap.add_argument("--slice"), ap.add_argument("--attempt")
    ap.add_argument("--start"), ap.add_argument("--spec", type=Path), ap.add_argument("--reference", type=Path)
    ap.add_argument("--properties", type=Path), ap.add_argument("--agent-tests")
    ap.add_argument("--issue"), ap.add_argument("--target"), ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--update-summary", choices=["ci", "decision"])
    ap.add_argument("--decision", default="")
    a = ap.parse_args()
    att = a.attempt_dir.resolve()
    summary = [sys.executable, OP / "post-attempt-summary.py", att]
    if a.update_summary:
        extra = ["--decision", a.decision] if a.update_summary == "decision" else []
        step(f"summary ({a.update_summary})", False, *summary, "--stage", a.update_summary, *extra)
        return
    need = ["evidence_id", "slice", "attempt", "start", "spec", "reference", "agent_tests"]
    missing = [n for n in need if getattr(a, n) is None]
    if missing:
        ap.error("missing " + ", ".join("--" + n.replace("_", "-") for n in missing))

    step("1 freeze", (att / "freeze-record.json").exists(),
         sys.executable, OP / "freeze-attempt.py", a.evidence_id, att, "--start", a.start)
    cand = load(att / "freeze-record.json")["candidate_sha"]
    code = step("2 TDD check", (att / "tdd-check.json").exists(),
                sys.executable, OP / "tdd-check.py", att, "--start", a.start, "--candidate", cand,
                "--slice", a.slice, "--attempt", a.attempt, "--workspace", WS, "-o", att / "tdd-check.json", ok=(0, 1))
    if load(att / "tdd-check.json")["verdict"]["red_gate"] != "pass":
        sys.exit("RED gate failed: the run stops before the push (D25)")
    evaluate = [OP / "evaluate-attempt.sh", att, a.agent_tests, a.reference.resolve()]
    if a.properties:
        evaluate += ["--properties", a.properties.resolve()]
    step("3 hidden reference", (att / "evaluation" / "reference-summary.json").exists(), *evaluate)
    publish = [sys.executable, OP / "publish-attempt.py", a.slice, a.attempt, att, a.spec.resolve()]
    publish += (["--issue", a.issue] if a.issue else []) + (["--target", a.target] if a.target else [])
    publish += ["--no-push"] if a.no_push else []
    pub = load(att / "publish-record.json") or {}
    step("4 publish", bool(pub.get("pull_request_url")) or (a.no_push and bool(pub)), *publish)
    if a.no_push:
        print("== --no-push: stopped after the TDD-result commit")
        return
    record = load(att / "pr-summary" / "record.json") or {}
    step("5 summary (open)", any(v["stage"] == "open" for v in record.get("versions", [])), *summary, "--stage", "open")
    ci_steps(att)
    step("9 summary (ci)", False, *summary, "--stage", "ci")
    print("Next: requirement mapping (G2) and mutation triage, then --update-summary ci; "
          "after the human decision, --update-summary decision --decision TEXT")


if __name__ == "__main__":
    main()
