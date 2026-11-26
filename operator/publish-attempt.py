#!/usr/bin/env python3
"""Publish a frozen, checked attempt (guide Procedure F6; decisions D25, D30, D33, D34).

Usage: publish-attempt.py SLICE_ID ATTEMPT_ID ATTEMPT_DIR SPECIFICATION
                          [--target app01/<module>.py] [--issue N] [--no-push]
  e.g. publish-attempt.py slice-01 attempt-01 artifacts/slice-01/attempt-01 \\
           operator/specifications/slice-01.md --issue 2

Requires ATTEMPT_DIR/tdd-check.json from operator/tdd-check.py with a passing RED gate, and the
workspace on a slice-* branch whose HEAD is the checked candidate. For an attempt whose manifest says
"workflow": "formal-d45", it also requires the local hidden-reference evaluation to exist
(ATTEMPT_DIR/evaluation/reference-summary.json, decision D45); its pass/fail result is never read, so a
failing hidden result cannot stop or change the push. It then:
  1. writes review-input/SLICE/ATTEMPT/ (specification.md, tdd-check.json, mutation.json) and
     commits only that folder: the TDD-result commit;
  2. pushes the branch to origin and opens the PR on the first attempt; later attempts update it;
  3. writes ATTEMPT_DIR/publish-record.json and updates run-manifest.json
     (tdd_result_commit, pull_request_url).
--target names the mutation target when the attempt changed more than one implementation module.
--no-push stops after the commit (rehearsals). NGTDD_WORKSPACE overrides the workspace path.
A rerun resumes after an interrupted push or PR step: when HEAD is already this attempt's
TDD-result commit on top of the candidate, it is reused. The PR goes to the repository of the
workspace's origin remote, never to another remote such as upstream.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

WS = Path(os.environ.get("NGTDD_WORKSPACE", Path.home() / "ngtdd-workspace/NoteGenius"))
PROJECT = Path(__file__).resolve().parent.parent


def run(*args, check=True):
    r = subprocess.run(args, cwd=WS, capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"{' '.join(args)} failed:\n{r.stdout}{r.stderr}")
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slice_id")
    ap.add_argument("attempt_id")
    ap.add_argument("attempt_dir", type=Path)
    ap.add_argument("specification", type=Path)
    ap.add_argument("--target")
    ap.add_argument("--issue")
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()
    att, spec = a.attempt_dir.resolve(), a.specification.resolve()

    check = json.loads((att / "tdd-check.json").read_text())
    if check["verdict"]["red_gate"] != "pass":
        sys.exit("RED gate failed: the run stops before the push (D25)")
    manifest_path = att / "run-manifest.json"
    workflow = json.loads(manifest_path.read_text()).get("workflow") if manifest_path.exists() else None
    if workflow == "formal-d45" and not (att / "evaluation" / "reference-summary.json").exists():
        sys.exit("D45: run the local hidden-reference evaluation (evaluate-attempt.sh) before the push")
    cand = check["candidate_sha"]
    if not cand:
        sys.exit("tdd-check.json has no candidate_sha (run tdd-check.py with --candidate)")
    branch = run("git", "branch", "--show-current").stdout.strip()
    if not branch.startswith("slice-"):
        sys.exit(f"branch {branch!r} is not a slice-* branch")
    rel = f"review-input/{a.slice_id}/{a.attempt_id}"
    head = run("git", "rev-parse", "HEAD").stdout.strip()
    resume = False
    if head != cand:
        parent = run("git", "rev-parse", "HEAD^", check=False).stdout.strip()
        touched = run("git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").stdout.split()
        if parent == cand and touched and all(f.startswith(rel + "/") for f in touched):
            resume = True
        else:
            sys.exit(f"HEAD is not the checked candidate {cand}")

    target = a.target
    if not target:
        changed = [p for p in check["implementation_files_changed"]
                   if p.startswith("app01/") and p.endswith(".py") and "/migrations/" not in p]
        if len(changed) != 1:
            sys.exit(f"attempt changed {len(changed)} implementation modules {changed}; pass --target")
        target = changed[0]
    tests = f"app01/tests/agent/{a.slice_id.replace('-', '_')}/"
    if not (WS / "backend" / tests).is_dir():
        sys.exit(f"agent test directory backend/{tests} not found")

    out = WS / rel
    if not resume:
        if out.exists():
            sys.exit(f"{rel} already exists")
        out.mkdir(parents=True)
        shutil.copyfile(spec, out / "specification.md")
        shutil.copyfile(att / "tdd-check.json", out / "tdd-check.json")
        (out / "mutation.json").write_text(json.dumps({"target": target, "tests": tests}, indent=2) + "\n")
        run("git", "add", rel)
        run("git", "commit", "-q", "-m", f"evidence({a.slice_id}): {a.attempt_id} TDD-evidence result",
            "-m", f"Candidate {cand}. Adds only {rel} (decision D33).")
    elif json.loads((out / "mutation.json").read_text()) != {"target": target, "tests": tests}:
        sys.exit("existing TDD-result commit names a different mutation target")
    result = run("git", "rev-parse", "HEAD").stdout.strip()
    touched = run("git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").stdout.split()
    if any(not f.startswith(rel + "/") for f in touched):
        sys.exit(f"TDD-result commit touches files outside {rel}: {touched}")

    pr_url, push_output = "", ""
    if not a.no_push:
        r = run("git", "push", "-u", "origin", branch)
        push_output = r.stdout + r.stderr
        origin = run("git", "remote", "get-url", "origin").stdout.strip()
        m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", origin)
        if not m:
            sys.exit(f"origin {origin!r} is not a GitHub repository")
        repo = m.group(1)
        pr_url = run("gh", "pr", "list", "--repo", repo, "--head", branch, "--state", "open",
                     "--json", "url", "--jq", '.[0].url // ""').stdout.strip()
        if not pr_url:
            title = spec.read_text().splitlines()[0].lstrip("# ").strip()
            body = (f"Formal slice {a.slice_id} (decisions D30-D34).\n\n"
                    + (f"Closes #{a.issue}\n\n" if a.issue else "")
                    + f"- Frozen candidate: `{cand}`\n- TDD-result commit: `{result}` (`{rel}/`)\n"
                    + f"- Evidence: `{att.relative_to(PROJECT) if att.is_relative_to(PROJECT) else att}/` in the final-project repository\n\n"
                    + "CI runs tests, coverage, mutation testing, and both LLM reviews on every update; "
                    + "the human decides.\n")
            pr_url = run("gh", "pr", "create", "--repo", repo, "--base", "main", "--head", branch,
                         "--title", f"{a.slice_id}: {title}", "--body", body).stdout.strip()

    record = {"slice_id": a.slice_id, "attempt_id": a.attempt_id, "candidate_sha": cand,
              "tdd_result_commit": result, "branch": branch, "mutation_target": target,
              "mutation_tests": tests, "pull_request_url": pr_url, "push_output": push_output,
              "published_at": datetime.now(timezone.utc).isoformat()}
    (att / "publish-record.json").write_text(json.dumps(record, indent=2) + "\n")
    manifest = att / "run-manifest.json"
    if manifest.exists():
        m = json.loads(manifest.read_text())
        m["tdd_result_commit"], m["pull_request_url"] = result, pr_url
        manifest.write_text(json.dumps(m, indent=2) + "\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
