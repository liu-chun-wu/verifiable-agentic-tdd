#!/usr/bin/env python3
"""TDD-evidence check of a frozen attempt (guide Procedures F6 and G3; decisions D16, D22, D33).

Usage: tdd-check.py ATTEMPT_DIR --start SHA [--candidate SHA] [--slice ID] [--attempt ID]
                    [--workspace DIR] [-o OUTPUT]

Reads only the agent's records: ATTEMPT_DIR/agent-records/<record>/command.json (per-file
SHA-256 before and after each recorded run) and agent-records/tdd-log.jsonl, plus the start
and candidate commits in the workspace repository. It never reads a hidden reference.

Checks:
  red_runs_on_start_implementation   every RED run saw the start commit's implementation files
  red_before_first_implementation_change
                                     the last RED run started before implementation first changed
  tests_unchanged_after_implementation_began
                                     no test file changed once implementation had changed
  log_consistent_with_exit_codes     valid RED failed (exit != 0); already-green RED passed (exit 0)
  valid_red_has_green                every behavior test with a valid RED has a passing GREEN run
  regression_after_last_green        a passing regression run follows the last GREEN run
  every_red_record_logged            every RED record appears in the cycle log
  candidate_matches_last_record      (with --candidate) the committed files equal the last recorded state
  output_logs_match_recorded_hashes  every output.log still has the SHA-256 the recorder stored

Each test row carries short excerpts of its RED and GREEN output (failing line, assertion lines,
pytest summary) so that reviewers can judge whether a RED failed for the right reason (decision D36).
The other recorded runs (regression, refactor, verification) are listed with their exit codes and
excerpts, so every record the counts include is visible (pilot-04 finding F5, decided 2026-11-23).
Every RED, GREEN, and other record carries its start and finish time from command.json, and a
"timeline" block names the last RED run and the first record that saw changed implementation files,
so reviewers can check the RED-before-implementation order from the packet itself (pilot-06 finding
F6, decision D48).

The RED gate passes when every check passes. Writes the result as JSON (default
ATTEMPT_DIR/tdd-check.json) and prints the verdict.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

KIND = re.compile(r"-(red|green|refactor)(-retry\d+)?$")


def record_kind(name):
    m = KIND.search(name)
    if m:
        return m.group(1)
    if name.startswith("regression-") or name.endswith("-regression"):
        return "regression"
    if name.startswith("verify-"):
        return "verify"
    return "other"


def is_test(path):
    return path.startswith("app01/tests/") or Path(path).name == "conftest.py"


def git_hash(ws, commit, path):
    """SHA-256 of backend/<path> at commit, or None when the file does not exist there."""
    r = subprocess.run(["git", "-C", str(ws), "show", f"{commit}:backend/{path}"], capture_output=True)
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else None


def excerpt(log_path, max_assert=6, width=300):
    """The informative lines of a pytest run: failing source line, assertion lines, summary."""
    if not log_path.exists():
        return None
    lines = log_path.read_text(errors="replace").splitlines()
    pick = [l for l in lines if l.startswith(">")][:2]
    pick += [l for l in lines if l.startswith("E ")][:max_assert]
    pick += [l for l in lines if l.startswith(("FAILED ", "ERROR app01", "ERROR collecting"))][:3]
    summary = next((l for l in reversed(lines) if re.search(r"\b(passed|failed|error|no tests ran)\b", l)), None)
    if summary and summary not in pick:
        pick.append(summary)
    return [l[:width] for l in pick]


def load_records(records_dir):
    records = []
    for cmd in sorted(records_dir.glob("*/command.json")):
        c = json.loads(cmd.read_text())
        log = cmd.parent / "output.log"
        log_ok = log.exists() and hashlib.sha256(log.read_bytes()).hexdigest() == c.get("output_sha256")
        records.append({"name": cmd.parent.name, "kind": record_kind(cmd.parent.name),
                        "started_at": c["started_at"], "finished_at": c.get("finished_at"), "exit_code": c["exit_code"],
                        "argv": c["argv"], "before": c.get("before", {}), "after": c.get("after", {}),
                        "log_ok": log_ok, "excerpt": excerpt(log)})
    return sorted(records, key=lambda r: r["started_at"])


def load_log(records_dir):
    rows = []
    path = records_dir / "tdd-log.jsonl"
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                rows.append(json.loads(line))
    tests = []
    for row in rows:
        ids = [row["test_id"]] if "test_id" in row else row.get("test_ids", [])
        tests.append({"test_id": ids[0] if len(ids) == 1 else ids,
                      "requirement_ids": row.get("requirement_ids") or row.get("public_requirement_ids") or [],
                      "kind": row.get("kind"), "red_record": row.get("red_record"),
                      "red_classification": row.get("red_classification"),
                      "green_record": row.get("green_record")})
    return tests


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("attempt_dir", type=Path)
    ap.add_argument("--start", required=True, help="start commit of the attempt")
    ap.add_argument("--candidate", help="frozen candidate commit (formal attempts)")
    ap.add_argument("--slice", dest="slice_id")
    ap.add_argument("--attempt", dest="attempt_id")
    ap.add_argument("--workspace", type=Path, default=Path.home() / "ngtdd-workspace/NoteGenius")
    ap.add_argument("-o", "--output", type=Path)
    a = ap.parse_args()

    records_dir = a.attempt_dir / "agent-records"
    records = load_records(records_dir)
    if not records:
        sys.exit(f"no command records under {records_dir}")
    by_name = {r["name"]: r for r in records}
    tests = load_log(records_dir)

    paths = sorted({p for r in records for p in (*r["before"], *r["after"])})
    impl_paths = [p for p in paths if not is_test(p)]
    test_paths = [p for p in paths if is_test(p)]
    start = {p: git_hash(a.workspace, a.start, p) for p in impl_paths}

    def impl_changed(snapshot):
        return sorted(p for p in impl_paths if snapshot.get(p) != start[p])

    reds = [r for r in records if r["kind"] == "red"]
    greens = [r for r in records if r["kind"] == "green"]
    failures = []

    # RED runs saw the start implementation, before and after the run.
    red_bad = {r["name"]: impl_changed(r["before"]) + impl_changed(r["after"]) for r in reds}
    red_bad = {k: sorted(set(v)) for k, v in red_bad.items() if v}
    if red_bad:
        failures.append(f"RED runs with changed implementation files: {red_bad}")

    first_impl = next((r for r in records if impl_changed(r["before"])), None)
    last_red = max((r["started_at"] for r in reds), default=None)
    last_red_rec = max(reds, key=lambda r: r["started_at"], default=None)
    greens_sorted = sorted(greens, key=lambda r: r["started_at"])
    red_before_impl = first_impl is None or last_red is None or last_red < first_impl["started_at"]
    if not red_before_impl:
        failures.append(f"a RED run started after implementation changed (first change seen at {first_impl['name']})")

    # Tests stay unchanged once implementation began.
    changed_tests = []
    if first_impl is not None:
        idx = records.index(first_impl)
        prev = records[idx - 1]["after"] if idx > 0 else first_impl["before"]
        reference = {p: prev.get(p) for p in test_paths}
        for r in records[idx:]:
            for snap in (r["before"], r["after"]):
                changed_tests += [p for p in test_paths if snap.get(p) != reference[p]]
        changed_tests = sorted(set(changed_tests))
        if changed_tests:
            failures.append(f"test files changed after implementation began: {changed_tests}")

    # Cycle log against exit codes.
    rows, log_problems, green_problems, gate_problems = [], [], [], []
    for t in tests:
        red = by_name.get(t["red_record"] or "")
        green = by_name.get(t["green_record"] or "")
        row = dict(t, red_exit=red["exit_code"] if red else None, green_exit=green["exit_code"] if green else None,
                   red_started_at=red["started_at"] if red else None, red_finished_at=red["finished_at"] if red else None,
                   green_started_at=green["started_at"] if green else None, green_finished_at=green["finished_at"] if green else None,
                   red_excerpt=red["excerpt"] if red else None, green_excerpt=green["excerpt"] if green else None)
        cls = t["red_classification"]
        if red is None:
            log_problems.append(f"{t['test_id']}: RED record {t['red_record']!r} missing")
        elif cls == "valid-behavioral-failure" and red["exit_code"] == 0:
            log_problems.append(f"{t['test_id']}: logged as valid RED but {t['red_record']} passed")
        elif cls == "already-green" and red["exit_code"] != 0:
            log_problems.append(f"{t['test_id']}: logged as already-green but {t['red_record']} failed")
        if cls == "valid-behavioral-failure" and t["kind"] == "behavior-development":
            if green is None or green["exit_code"] != 0:
                green_problems.append(f"{t['test_id']}: valid RED without a passing GREEN record")
        if cls == "already-green" and t["kind"] == "behavior-development":
            gate_problems.append(f"{t['test_id']}: behavior test passed at the RED gate (D16: stop as characterization or revise the test)")
        rows.append(row)
    failures += log_problems + green_problems + gate_problems

    logged = {t["red_record"] for t in tests}
    unlogged = sorted(r["name"] for r in reds if r["name"] not in logged)
    if unlogged:
        failures.append(f"RED records missing from the cycle log: {unlogged}")

    last_green = max((r["started_at"] for r in greens), default=None)
    regressions = [r for r in records if r["kind"] == "regression" and (last_green is None or r["started_at"] > last_green)]
    regression_ok = bool(regressions) and regressions[-1]["exit_code"] == 0
    if not regression_ok:
        failures.append("no passing regression run after the last GREEN run")

    bad_logs = sorted(r["name"] for r in records if not r["log_ok"])
    if bad_logs:
        failures.append(f"output.log missing or changed since recording: {bad_logs}")

    candidate_check = None
    if a.candidate:
        last = records[-1]["after"]
        mismatched = sorted(p for p in paths if p in last and git_hash(a.workspace, a.candidate, p) != last[p])
        candidate_check = not mismatched
        if mismatched:
            failures.append(f"candidate commit differs from the last recorded state: {mismatched}")

    kinds = {}
    for t in tests:
        key = f"{t['kind']}/{t['red_classification']}"
        kinds[key] = kinds.get(key, 0) + 1
    behavior = [t for t in tests if t["kind"] == "behavior-development"]
    valid = [t for t in behavior if t["red_classification"] == "valid-behavioral-failure"]

    result = {
        "tool": "operator/tdd-check.py",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "slice_id": a.slice_id, "attempt_id": a.attempt_id,
        "start_sha": a.start, "candidate_sha": a.candidate,
        "records": len(records), "red_records": len(reds), "green_records": len(greens),
        "implementation_files_changed": impl_changed(records[-1]["after"]),
        "test_counts": kinds,
        "red_observation": {"behavior_cycles": len(behavior), "valid_red": len(valid)},
        "checks": {
            "red_runs_on_start_implementation": not red_bad,
            "red_before_first_implementation_change": red_before_impl,
            "tests_unchanged_after_implementation_began": not changed_tests,
            "log_consistent_with_exit_codes": not log_problems,
            "valid_red_has_green": not green_problems,
            "no_behavior_test_green_at_red_gate": not gate_problems,
            "regression_after_last_green": regression_ok,
            "every_red_record_logged": not unlogged,
            "candidate_matches_last_record": candidate_check,
            "output_logs_match_recorded_hashes": not bad_logs,
        },
        "timeline": {  # D48: the RED-before-implementation order, checkable from the packet
            "last_red": {"name": last_red_rec["name"], "started_at": last_red_rec["started_at"],
                         "finished_at": last_red_rec["finished_at"]} if last_red_rec else None,
            "first_record_with_changed_implementation": {"name": first_impl["name"], "started_at": first_impl["started_at"],
                                                         "files": impl_changed(first_impl["before"])} if first_impl else None,
            "first_green": {"name": greens_sorted[0]["name"], "started_at": greens_sorted[0]["started_at"]} if greens_sorted else None,
        },
        "tests": rows,
        "other_records": [{"name": r["name"], "kind": r["kind"], "exit_code": r["exit_code"], "started_at": r["started_at"],
                           "finished_at": r["finished_at"], "excerpt": r["excerpt"]} for r in records if r["kind"] not in ("red", "green")],
        "verdict": {"red_gate": "pass" if not failures else "fail", "failures": failures},
    }
    out = a.output or (a.attempt_dir / "tdd-check.json")
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"verdict": result["verdict"], "checks": result["checks"],
                      "red_observation": result["red_observation"], "output": str(out)}, indent=2))
    sys.exit(0 if not failures else 1)


if __name__ == "__main__":
    main()
