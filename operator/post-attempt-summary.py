#!/usr/bin/env python3
"""Post or update the attempt-summary comment on an attempt's PR (decision D45).

Usage: post-attempt-summary.py ATTEMPT_DIR --stage {open,ci,decision} [--decision TEXT] [--dry-run]

  open      right after the PR opens: TDD-evidence check, hidden-reference counts (examples and
            properties), diff coverage, and the requirement mapping if it already exists
  ci        after CI and both reviews: adds CI tests, full-suite coverage, mutation, review verdicts,
            the review isolation check, and the requirement mapping
  decision  after the human decision: adds --decision TEXT

Each stage rebuilds the whole comment from the attempt folder, so it can be rerun. The comment is found
by its hidden marker and edited in place; it is always a PR comment, never the PR description, and never
a committed file. It reads only count fields from fixed files, so reference row descriptions, gap notes,
and counterexamples cannot enter it while the reference is unreleased (D11, D35). Every posted version
is kept as ATTEMPT_DIR/pr-summary/NN-<stage>.md with ATTEMPT_DIR/pr-summary/record.json.
--dry-run prints the body and changes nothing.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

SCOPE = ["app01/models.py", "app01/serializers.py", "app01/views.py", "app01/permissions.py"]  # D10
REVIEWERS = ["code-reviewer", "pr-test-analyzer"]
VERDICT = re.compile(r"recommendation(?: is|:)\s*\**\s*([A-Z][A-Z_ -]*[A-Z])", re.I)
PR_URL = re.compile(r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)")


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def frac(n, d):
    return f"{n}/{d}"


def run_counts(run):
    return run.get("passed", 0), run.get("failed", 0) + run.get("error", 0) + run.get("errors", 0)


def find(runs, pattern):
    return next((v for k, v in (runs or {}).items() if re.search(pattern, k)), None)


def rows(att, stage, decision):
    out = []
    check = load(att / "tdd-check.json")
    if check:
        counts = check.get("test_counts") or {}
        charac = sum(v for k, v in counts.items() if k.startswith("characterization"))
        red = check.get("red_observation") or {}
        out.append(("TDD-evidence check", f"RED gate {check['verdict']['red_gate']} · "
                    f"{frac(red.get('valid_red', 0), red.get('behavior_cycles', 0))} valid RED · {charac} characterization"))
    summary = load(att / "evaluation" / "reference-summary.json")
    if summary:
        cand, orig = find(summary.get("runs"), r"reference-on-candidate"), find(summary.get("runs"), r"reference-on-(baseline|upstream)")
        parts = []
        if cand:
            p, f = run_counts(cand)
            parts.append(f"{frac(p, p + f)} pass on the candidate")
        if orig:
            p, f = run_counts(orig)
            parts.append(f"{frac(f, p + f)} fail on the original code")
        out.append(("Hidden reference: examples", " · ".join(parts) or "not run"))
        props = summary.get("properties")
        if props:
            pc, po = find(props.get("runs"), r"properties-on-candidate"), find(props.get("runs"), r"properties-on-(baseline|upstream)")
            parts = []
            if pc:
                p, f = run_counts(pc)
                parts.append(f"{frac(p, p + f)} hold on the candidate")
            if po:
                p, f = run_counts(po)
                parts.append(f"{frac(f, p + f)} fail on the original code")
            parts.append("repeat identical" if props.get("repeat_identical") else "**repeat differed**")
            out.append(("Hidden reference: properties", " · ".join(parts)))
    else:
        out.append(("Hidden reference", "pending (local evaluation)"))
    diff = load(att / "evaluation" / "diff-coverage.json")
    if diff:
        t = diff["totals"]
        out.append(("Diff coverage (agent tests)", f"statements {frac(t['covered_changed_statements'], t['changed_statements'])} · "
                    f"branches {frac(t['covered_changed_branches'], t['changed_branches'])}"))
    mapping = load(att / "test-requirement-map.json")
    if mapping and mapping.get("summary"):
        out.append(("Requirement mapping", f"mandatory {mapping['summary'].get('mandatory')} · all {mapping['summary'].get('all')}"))
    else:
        out.append(("Requirement mapping", "pending (operator, guide G2)"))
    if stage in ("ci", "decision"):
        junit = att / "ci" / "tests" / "junit.xml"
        if junit.exists():
            root = ET.parse(junit).getroot()
            suite = root if root.tag == "testsuite" else root.find("testsuite")
            n, fails = int(suite.get("tests", 0)), int(suite.get("failures", 0)) + int(suite.get("errors", 0))
            out.append(("CI tests", f"{n - fails - int(suite.get('skipped', 0))} passed · {fails} failed"))
        cov = load(att / "ci" / "tests" / "coverage.json")
        if cov:
            s = [cov["files"][m]["summary"] for m in SCOPE if m in cov.get("files", {})]
            out.append(("Coverage, full suite (fixed scope)",
                        f"statements {frac(sum(x['covered_lines'] for x in s), sum(x['num_statements'] for x in s))} · "
                        f"branches {frac(sum(x['covered_branches'] for x in s), sum(x['num_branches'] for x in s))}"))
        split = load(att / "evaluation" / "07-mutation" / "mutation-split.json")
        if split:
            changed = split.get("changed") or {}
            text = f"{frac(changed.get('killed', 0), sum(changed.values()))} killed before triage"
            triaged = (load(att / "run-manifest.json") or {}).get("mutation_analysis") or {}
            text += f" · {triaged['score']} after triage" if triaged.get("score") else " · triage pending"
            out.append(("Mutation, changed functions", text))
        verdicts = []
        for r in REVIEWERS:
            report = att / f"review-{r}.md"
            if report.exists():
                m = VERDICT.search(report.read_text())
                verdicts.append(f"{r}: {m.group(1).upper() if m else 'report posted'}")
            else:
                verdicts.append(f"{r}: pending")
        out.append(("Reviews", " · ".join(verdicts)))
        iso = load(att / "review-isolation.json")
        if iso:
            out.append(("Review isolation (D45)", "both reviewers: Read only, packet only" if iso.get("pass")
                        else "**failed**: " + ", ".join(n for n, r in iso["reviewers"].items() if not r.get("pass"))))
        else:
            out.append(("Review isolation (D45)", "pending"))
    out.append(("Human decision", decision if stage == "decision" else "pending"))
    return out


def body(att, stage, decision):
    pub = load(att / "publish-record.json") or {}
    attempt = f"{pub.get('slice_id')}/{pub.get('attempt_id')}"
    marker = f"<!-- ngtdd-attempt-summary {attempt} -->"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [marker, f"### Attempt summary · {pub.get('attempt_id')}", "",
             f"Candidate `{(pub.get('candidate_sha') or '')[:7]}` · TDD result `{(pub.get('tdd_result_commit') or '')[:7]}` · "
             f"stage **{stage}** · updated {now}", "", "| Check | Result |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in rows(att, stage, decision)]
    lines += ["", "Hidden-reference results are local counts only; the reference stays private until the slice is "
              "finished (D35, D45). This comment is outside the reviewers' packet (D29).", "",
              "🤖 Posted by the operator pipeline with [Claude Code](https://claude.com/claude-code)"]
    return marker, "\n".join(lines) + "\n"


def gh(*args, payload=None):
    r = subprocess.run(["gh", "api", *args] + (["--input", "-"] if payload is not None else []),
                       input=json.dumps(payload) if payload is not None else None, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"gh api {' '.join(args)} failed: {r.stderr}")
    return json.loads(r.stdout) if r.stdout.strip() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("attempt_dir", type=Path)
    ap.add_argument("--stage", choices=["open", "ci", "decision"], required=True)
    ap.add_argument("--decision", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    att = a.attempt_dir.resolve()
    if a.stage == "decision" and not a.decision:
        ap.error("--stage decision needs --decision TEXT")
    marker, text = body(att, a.stage, a.decision)
    if a.dry_run:
        sys.stdout.write(text)
        return
    pub = load(att / "publish-record.json") or {}
    m = PR_URL.match(pub.get("pull_request_url") or "")
    if not m:
        sys.exit("publish-record.json has no pull_request_url")
    repo, number = m.groups()
    comments = gh(f"repos/{repo}/issues/{number}/comments?per_page=100", "--paginate")
    mine = next((c for c in comments if (c.get("body") or "").startswith(marker)), None)
    if mine:
        c = gh("-X", "PATCH", f"repos/{repo}/issues/comments/{mine['id']}", payload={"body": text})
    else:
        c = gh("-X", "POST", f"repos/{repo}/issues/{number}/comments", payload={"body": text})
    folder = att / "pr-summary"
    folder.mkdir(exist_ok=True)
    record = load(folder / "record.json") or {"decision": "D45", "comment_id": c["id"], "url": c["html_url"],
                                              "created_at": c["created_at"], "versions": []}
    n = len(record["versions"]) + 1
    name = f"{n:02d}-{a.stage}.md"
    (folder / name).write_text(text)
    record["versions"].append({"file": name, "stage": a.stage, "posted_at": c["updated_at"],
                               "sha256": hashlib.sha256(text.encode()).hexdigest()})
    (folder / "record.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"{'updated' if mine else 'posted'} {c['html_url']} ({name})")


if __name__ == "__main__":
    main()
