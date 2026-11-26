#!/usr/bin/env python3
"""Diff coverage of an attempt's production changes (D41).

Measures how much of the production code an attempt added or modified is executed by the
agent-only test suite: statements on changed lines, and branches whose source line is a
changed line. Under strict TDD (D16) every changed line exists because a failing test
demanded it, so the expected result is 100% for both. The result is reported without a
threshold (D10); each uncovered changed line or branch is triaged by the human.

Usage:
  diff-coverage.py ARTIFACT_DIR
      reads  ARTIFACT_DIR/candidate-tracked.diff (start commit to frozen candidate)
             ARTIFACT_DIR/evaluation/agent-only-coverage.json
      writes ARTIFACT_DIR/evaluation/diff-coverage.json
  diff-coverage.py --diff FILE --coverage FILE [--out FILE] [--prefix backend/]

Changed lines are the "+" lines of the unified diff in the candidate version of each file.
Test files (any path segment "tests" or a file named test_*.py / *_test.py / conftest.py)
are excluded. Changed production files outside the coverage scope are listed as unmeasured.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def is_test_path(path):
    parts = Path(path).parts
    name = parts[-1]
    return ("tests" in parts or name.startswith("test_") or name.endswith("_test.py")
            or name == "conftest.py")


def changed_lines(diff_text):
    """Map each changed .py file (candidate path) to the set of added line numbers."""
    files, path, line = {}, None, 0
    for raw in diff_text.splitlines():
        if raw.startswith("+++ "):
            target = raw[4:].strip()
            path = None if target == "/dev/null" else re.sub(r"^b/", "", target)
            if path is not None and path.endswith(".py"):
                files.setdefault(path, set())
            else:
                path = None
            continue
        if raw.startswith("--- ") or raw.startswith("diff --git"):
            continue
        m = HUNK.match(raw)
        if m:
            line = int(m.group(1))
            continue
        if path is None:
            continue
        if raw.startswith("+"):
            files[path].add(line)
            line += 1
        elif raw.startswith("-") or raw.startswith("\\"):
            continue
        else:
            line += 1
    return files


def ranges(numbers):
    out, nums = [], sorted(numbers)
    for n in nums:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return [f"{a}" if a == b else f"{a}-{b}" for a, b in out]


def pct(covered, total):
    return None if total == 0 else round(100.0 * covered / total, 1)


def measure(diff_text, coverage, prefix):
    cov_files = coverage["files"]
    report = {"files": {}, "unmeasured_production_files": [], "excluded_test_files": []}
    tot = {"changed_statements": 0, "covered_changed_statements": 0,
           "changed_branches": 0, "covered_changed_branches": 0}
    for path, lines in sorted(changed_lines(diff_text).items()):
        if is_test_path(path):
            report["excluded_test_files"].append(path)
            continue
        key = path[len(prefix):] if prefix and path.startswith(prefix) else path
        if key not in cov_files:
            report["unmeasured_production_files"].append(path)
            continue
        f = cov_files[key]
        executed, missing = set(f["executed_lines"]), set(f["missing_lines"])
        stmts = lines & (executed | missing)
        covered = stmts & executed
        hit = [a for a in f.get("executed_branches", []) if a[0] in lines]
        miss = [a for a in f.get("missing_branches", []) if a[0] in lines]
        entry = {
            "changed_lines": ranges(lines),
            "changed_statements": len(stmts),
            "covered_changed_statements": len(covered),
            "uncovered_changed_lines": sorted(stmts - covered),
            "changed_branches": len(hit) + len(miss),
            "covered_changed_branches": len(hit),
            "uncovered_changed_branches": sorted(miss),
        }
        entry["statement_percent"] = pct(entry["covered_changed_statements"], entry["changed_statements"])
        entry["branch_percent"] = pct(entry["covered_changed_branches"], entry["changed_branches"])
        report["files"][key] = entry
        for k in tot:
            tot[k] += entry[k]
    tot["statement_percent"] = pct(tot["covered_changed_statements"], tot["changed_statements"])
    tot["branch_percent"] = pct(tot["covered_changed_branches"], tot["changed_branches"])
    report["totals"] = tot
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("artifact_dir", nargs="?", type=Path)
    ap.add_argument("--diff", type=Path)
    ap.add_argument("--coverage", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--prefix", default="backend/",
                    help="path prefix of the diff that the coverage paths omit (default: backend/)")
    a = ap.parse_args()
    if a.artifact_dir:
        a.diff = a.diff or a.artifact_dir / "candidate-tracked.diff"
        a.coverage = a.coverage or a.artifact_dir / "evaluation" / "agent-only-coverage.json"
        a.out = a.out or a.artifact_dir / "evaluation" / "diff-coverage.json"
    if not (a.diff and a.coverage):
        ap.error("give ARTIFACT_DIR, or --diff and --coverage")
    coverage = json.loads(a.coverage.read_text())
    if not coverage.get("meta", {}).get("branch_coverage"):
        sys.exit(f"{a.coverage}: coverage was measured without branch coverage")
    report = {
        "metric": "diff coverage of production changes by the agent-only suite (D41)",
        "diff": str(a.diff),
        "coverage": str(a.coverage),
        "branch_rule": "a branch counts when its source line is a changed line",
        **measure(a.diff.read_text(), coverage, a.prefix),
    }
    text = json.dumps(report, indent=2) + "\n"
    if a.out:
        a.out.write_text(text)
    t = report["totals"]
    fmt = lambda c, n: f"{c}/{n}" if n else "N/A (none changed)"
    print("diff coverage (agent-only): statements "
          f"{fmt(t['covered_changed_statements'], t['changed_statements'])}, "
          f"branches {fmt(t['covered_changed_branches'], t['changed_branches'])}")
    for path, e in report["files"].items():
        if e["uncovered_changed_lines"] or e["uncovered_changed_branches"]:
            print(f"  {path}: uncovered lines {e['uncovered_changed_lines']}, "
                  f"uncovered branches {e['uncovered_changed_branches']}")
    if not a.out:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
