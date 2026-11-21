#!/usr/bin/env python3
"""Workflow dashboard: every attempt's stage and each agent's status, live or replayed.

One read-only server for all attempts. The overview page (/) lists the attempts
it finds under artifacts/: running ones first, then finished ones with Open and
Replay buttons. Each attempt has its own dashboard at /a/<attempt>: workflow
stage, the status of every agent (implementation agent, code-reviewer,
pr-test-analyzer), the RED/GREEN record grid with D16 checks, evaluation
results and the human decision.

Running attempts are found by the folder layout of the execution guide: the
transcript in artifacts/<slice>/<attempt>/ and the recorder output in
$AGENT_EVIDENCE/<slice>/<attempt>/. After the freeze, the records are read from
artifacts/<slice>/<attempt>/agent-records/.

The server only reads files. It writes nothing, binds to 127.0.0.1, and serves
only discovered attempts. The raw records stay the evidence.

Usage (from the repository root):
    operator/dashboard/server.py            # then open http://127.0.0.1:8765/
    operator/dashboard/server.py --list     # show the attempts it finds

Requires Python 3.8+ and nothing else.
"""

import argparse
import json
import os
import re
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_AGENT_EVIDENCE = "~/ngtdd-workspace/NoteGenius/.agent-evidence"
PAGE = os.path.join(HERE, "dashboard.html")
REVIEWERS = ("code-reviewer", "pr-test-analyzer")
STALE_AFTER = 30 * 60  # seconds without transcript growth before a result-less session counts as stopped
PYTEST_COUNT = re.compile(r"(\d+) (passed|failed|error|errors)\b")
VERDICT = re.compile(r"recommendation(?: is|:)\s*\**\s*([A-Z][A-Z_ -]*[A-Z])", re.I)
STATUS_LINE = re.compile(r"^Status:\s*(.+?)\s*$", re.M)


# ---------------------------------------------------------------- helpers

def parse_time(value):
    """ISO 8601 string -> epoch seconds (float), or None."""
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp()
    except ValueError:
        return None


_cache = {}
_cache_lock = threading.Lock()


def cached(path, parse):
    """Parse a file once per (size, mtime); growing live files are re-read."""
    try:
        stat = os.stat(path)
    except OSError:
        return None
    key = (path, parse.__name__)
    stamp = (stat.st_size, stat.st_mtime_ns)
    with _cache_lock:
        hit = _cache.get(key)
        if hit and hit[0] == stamp:
            return hit[1]
    try:
        value = parse(path)
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    with _cache_lock:
        _cache[key] = (stamp, value)
    return value


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def read_jsonl(path):
    """Read JSON lines; skip a partial last line of a file still being written."""
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows


def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def file_role(path):
    name = os.path.basename(path)
    if "/tests/" in "/" + path or name.startswith("test_") or name == "conftest.py":
        return "test"
    if name.endswith(".py"):
        return "implementation"
    return "configuration"


def record_kind(name):
    if name.endswith("-red"):
        return "red"
    if name.endswith("-green"):
        return "green"
    if "regression" in name:
        return "regression"
    if name.startswith("verify"):
        return "verify"
    return "other"


def record_group(name):
    return re.sub(r"-(red|green|regression)$", "", name)


def pytest_counts(text):
    counts = {"passed": 0, "failed": 0}
    lines = [line for line in text.strip().splitlines() if PYTEST_COUNT.search(line)]
    if lines:
        for number, word in PYTEST_COUNT.findall(lines[-1]):
            counts["passed" if word == "passed" else "failed"] += int(number)
    return counts


# ---------------------------------------------------------------- sources

def read_records(records_dir):
    """One entry per recorder folder, ordered by start time, with edit analysis."""
    if not records_dir or not os.path.isdir(records_dir):
        return []
    found = []
    for name in sorted(os.listdir(records_dir)):
        folder = os.path.join(records_dir, name)
        if not os.path.isdir(folder) or name in ("changes", "file-versions"):
            continue
        command_path = os.path.join(folder, "command.json")
        if os.path.exists(command_path):
            command = cached(command_path, read_json)
            if not command:
                continue
            found.append({"name": name, "command": command, "running": False,
                          "started": parse_time(command.get("started_at"))})
        elif os.path.exists(os.path.join(folder, "output.log")) or os.path.isdir(os.path.join(folder, "before")):
            found.append({"name": name, "command": None, "running": True,
                          "started": os.stat(folder).st_mtime})
    found.sort(key=lambda r: (r["started"] or 0, r["name"]))

    records, previous_after, baseline_impl = [], None, None
    for item in found:
        command = item["command"] or {}
        before = command.get("before") or {}
        after = command.get("after") or {}
        if baseline_impl is None and before:
            baseline_impl = {p: h for p, h in before.items() if file_role(p) == "implementation"}
        edits_before = []
        if previous_after is not None and before:
            edits_before = sorted(p for p in set(before) | set(previous_after) if before.get(p) != previous_after.get(p))
        elif previous_after is None and before:
            edits_before = []
        edits_during = sorted(p for p in set(before) | set(after) if before and after and before.get(p) != after.get(p))
        impl_changed = sorted(p for p, h in (baseline_impl or {}).items() if before and before.get(p) != h)
        test_id = next((a for a in command.get("argv", []) if "::" in a), None)
        output = ""
        if not item["running"]:
            output = cached(os.path.join(records_dir, item["name"], "output.log"), read_text) or ""
        records.append({
            "name": item["name"],
            "kind": record_kind(item["name"]),
            "group": record_group(item["name"]),
            "running": item["running"],
            "started": item["started"],
            "finished": parse_time(command.get("finished_at")),
            "exit": command.get("exit_code"),
            "test": test_id.split("::", 1)[1] if test_id else None,
            "counts": pytest_counts(output) if output else None,
            "edits_before": [{"path": p, "role": file_role(p)} for p in edits_before],
            "edits_during": [{"path": p, "role": file_role(p)} for p in edits_during],
            "impl_changed_from_baseline": impl_changed,
        })
        if after:
            previous_after = after
    return records


def read_session(path):
    """Summarize a Claude Code stream-json transcript."""
    rows = cached(path, read_jsonl)
    if rows is None:
        return None
    session = {"start": None, "end": None, "last": None, "result": None, "skills": [],
               "denials": [], "tdd_log_writes": [], "model": None}
    last_time = None
    for row in rows:
        stamp = parse_time(row.get("timestamp"))
        if stamp:
            last_time = stamp
            session["start"] = session["start"] or stamp
            session["last"] = stamp
        kind, subtype = row.get("type"), row.get("subtype")
        if kind == "system" and subtype == "init":
            session["model"] = row.get("model")
        if kind == "system" and subtype == "permission_denied":
            session["denials"].append({"t": last_time, "tool": row.get("tool_name")})
        if kind == "assistant":
            for part in (row.get("message") or {}).get("content") or []:
                if not isinstance(part, dict) or part.get("type") != "tool_use":
                    continue
                payload = part.get("input") or {}
                if part.get("name") == "Skill":
                    session["skills"].append({"t": last_time, "name": payload.get("skill") or payload.get("name")})
                if "tdd-log" in json.dumps(payload):
                    session["tdd_log_writes"].append(last_time)
        if kind == "result":
            session["end"] = last_time
            session["result"] = {
                "ok": subtype == "success" and not row.get("is_error"),
                "subtype": subtype,
                "turns": row.get("num_turns"),
                "cost_usd": row.get("total_cost_usd"),
                "duration_s": (row.get("duration_ms") or 0) / 1000.0,
            }
    return session


def read_tdd_log(records_dir, session):
    rows = cached(os.path.join(records_dir, "tdd-log.jsonl"), read_jsonl) if records_dir else None
    if not rows:
        return []
    writes = [t for t in (session or {}).get("tdd_log_writes", []) if t]
    stamp = writes[-1] if writes else (session or {}).get("end")
    entries = []
    for row in rows:
        requirements = row.get("requirement_ids") or row.get("requirements") or row.get("requirement") or []
        if isinstance(requirements, str):
            requirements = [requirements]
        entries.append({
            "t": stamp,
            "test": (row.get("test_id") or "").split("::")[-1],
            "requirements": requirements,
            "kind": row.get("kind"),
            "red_record": row.get("red_record"),
            "green_record": row.get("green_record"),
            "classification": row.get("red_classification"),
            "reason": row.get("red_reason"),
        })
    return entries


def read_evaluation(attempt_dir):
    folder = os.path.join(attempt_dir, "evaluation")
    if not os.path.isdir(folder):
        return [], None
    checks = []
    for name in sorted(os.listdir(folder)):
        command = cached(os.path.join(folder, name, "command.json"), read_json)
        if not command:
            continue
        output = cached(os.path.join(folder, name, "output.log"), read_text) or ""
        checks.append({
            "name": name,
            "started": parse_time(command.get("started_at")),
            "finished": parse_time(command.get("finished_at")),
            "exit": command.get("exit_code"),
            "counts": pytest_counts(output),
        })
    coverage = cached(os.path.join(folder, "agent-only-coverage.json"), read_json)
    percent = None
    if coverage:
        percent = (coverage.get("totals") or {}).get("percent_covered")
    return checks, percent


def read_review_report(attempt_dir, reviewer):
    text = cached(os.path.join(attempt_dir, "review-%s.md" % reviewer), read_text)
    if not text:
        return None
    match = VERDICT.search(text)
    first = next((line.strip() for line in text.splitlines()
                  if line.strip() and not line.lstrip().startswith(("#", "|", ">", "-", "Status:"))), "")
    first = re.sub(r"[*`]", "", first)
    sentence = re.split(r"(?<=[.!?])\s", first, maxsplit=1)[0]
    if len(sentence) > 180:
        sentence = sentence[:177].rstrip() + "…"
    return {"verdict": match.group(1).upper() if match else None, "summary": sentence,
            "file": "review-%s.md" % reviewer}


# ---------------------------------------------------------------- state

def build_state(key, attempt_dir, records_dir):
    manifest = cached(os.path.join(attempt_dir, "run-manifest.json"), read_json) or {}
    impl = read_session(os.path.join(attempt_dir, "transcript.jsonl"))
    reviews = {}
    for reviewer in REVIEWERS:
        session = read_session(os.path.join(attempt_dir, "review-%s.jsonl" % reviewer))
        if session:
            session["report"] = read_review_report(attempt_dir, reviewer)
        reviews[reviewer] = session
    records = read_records(records_dir)
    tdd = read_tdd_log(records_dir, impl)
    checks, coverage = read_evaluation(attempt_dir)

    eval_times = [c["started"] for c in checks if c["started"]]
    review_times = [s["start"] for s in reviews.values() if s and s["start"]]
    freeze = None
    frozen = (os.path.exists(os.path.join(attempt_dir, "freeze-record.json")) or manifest.get("freeze")
              or "frozen" in str(manifest.get("status") or "") or bool(checks))
    if frozen:
        after_impl = (impl or {}).get("end") or (impl or {}).get("last")
        nxt = min(eval_times + review_times) if (eval_times or review_times) else None
        freeze = {"t": (nxt - 1) if nxt else after_impl}

    mutation = manifest.get("mutation_analysis")
    if mutation:
        ends = [c["finished"] or c["started"] for c in checks if c["started"]]
        mutation = dict(mutation, t=(max(ends) + 1) if ends else None)

    decision = None
    review_text = cached(os.path.join(attempt_dir, "human-review.md"), read_text)
    if review_text:
        status = STATUS_LINE.search(review_text)
        ends = [s["end"] for s in reviews.values() if s and s["end"]]
        text = re.sub(r"\*", "", status.group(1)) if status else "Recorded in human-review.md"
        decision = {"t": (max(ends) + 1) if ends else None, "status": text,
                    "pending": bool(re.search(r"awaiting|proposed|pending|draft", text, re.I))}

    # A session with no final result line ended abnormally (timeout, crash, Ctrl+C) when the
    # attempt is already frozen (implementation only) or its transcript has been idle too long.
    now = datetime.now(timezone.utc).timestamp()
    for name, sess in [("implementation", impl)] + list(reviews.items()):
        if not sess or not sess["start"] or sess["end"]:
            continue
        path = os.path.join(attempt_dir, "transcript.jsonl" if name == "implementation" else "review-%s.jsonl" % name)
        try:
            idle = now - os.stat(path).st_mtime
        except OSError:
            idle = 0
        if (name == "implementation" and frozen) or idle > STALE_AFTER:
            sess["end"] = sess["last"] or sess["start"]
            sess["result"] = {"ok": False, "subtype": "ended without a final result (stopped, timed out or crashed)",
                              "turns": None, "cost_usd": None, "duration_s": sess["end"] - sess["start"]}

    # Live: the attempt is not frozen yet, or a session (for example a reviewer) is still running.
    running = [n for n, sess in [("implementation", impl)] + list(reviews.items())
               if sess and sess["start"] and not sess["end"]]
    live = not frozen or bool(running)
    times = [t for t in [(impl or {}).get("last"), (freeze or {}).get("t"), (mutation or {}).get("t"),
                         (decision or {}).get("t")] if t]
    times += [r["finished"] or r["started"] for r in records if r["started"]]
    times += [c["finished"] or c["started"] for c in checks if c["started"]]
    times += [sess["last"] for sess in reviews.values() if sess and sess["last"]]

    return {
        "key": key,
        "latest": max(times) if times else None,
        "attempt": {
            "dir": os.path.relpath(attempt_dir),
            "id": manifest.get("attempt_id") or os.path.basename(os.path.normpath(attempt_dir)),
            "slice": manifest.get("slice_id") or os.path.basename(os.path.dirname(os.path.normpath(attempt_dir))),
            "specification": manifest.get("specification_version"),
            "model": manifest.get("model") or (impl or {}).get("model"),
            "time_limit_minutes": manifest.get("time_limit_minutes"),
            "status": manifest.get("status"),
            "red_gate_check": manifest.get("red_gate_check"),
        },
        "live": live,
        "now": datetime.now(timezone.utc).timestamp(),
        "records_dir": os.path.relpath(records_dir) if records_dir else None,
        "sessions": {"implementation": impl, **reviews},
        "records": records,
        "tdd": tdd,
        "evaluation": checks,
        "coverage": coverage,
        "mutation": mutation,
        "freeze": freeze,
        "decision": decision,
    }


# ---------------------------------------------------------------- discovery

SKIP_DIRS = {"agent-records", "evaluation", "file-versions", "changes", "before", "after", "mutants",
             "survivors", "__pycache__"}
ATTEMPT_NAME = re.compile(r"(attempt|pilot)-\d+$")


def holds_records(folder):
    """True when the folder directly contains recorder output (one subfolder per command)."""
    try:
        entries = os.listdir(folder)
    except OSError:
        return False
    if "tdd-log.jsonl" in entries:
        return True
    return any(os.path.exists(os.path.join(folder, e, "command.json")) or os.path.exists(os.path.join(folder, e, "output.log"))
               for e in entries if os.path.isdir(os.path.join(folder, e)))


def discover(artifacts_root, evidence_root):
    """Map attempt key (path under artifacts/) -> (attempt folder, records folder).

    A folder is an attempt when it holds a run manifest or frozen agent records,
    when the agent workspace has records for it (same relative path, or the
    pilots' flat layout <attempt>), or when it is named attempt-NN or pilot-NN. Isolation checks such as canary/ have none
    of these and are left out.
    """
    attempts = {}
    for dirpath, dirnames, filenames in os.walk(artifacts_root):
        rel = os.path.relpath(dirpath, artifacts_root)
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        if rel == ".":
            continue
        # Workspace records: same relative path (artifacts/<slice>/<attempt> -> <slice>/<attempt>),
        # or the flat layout the pilots use (artifacts/pilot/pilot-03 -> pilot-03).
        candidates = [os.path.join(evidence_root, rel), os.path.join(evidence_root, os.path.basename(dirpath))] if evidence_root else []
        existing = [c for c in candidates if os.path.isdir(c)]
        live_records = next((c for c in existing if holds_records(c)), existing[0] if existing else None)
        has_live = bool(live_records) and holds_records(live_records)
        frozen_records = os.path.join(dirpath, "agent-records")
        if ("run-manifest.json" in filenames or os.path.isdir(frozen_records) or has_live
                or ATTEMPT_NAME.match(os.path.basename(dirpath))):
            records = frozen_records if os.path.isdir(frozen_records) else (live_records or frozen_records)
            attempts[rel.replace(os.sep, "/")] = (dirpath, records)
            dirnames[:] = []
        elif rel.count(os.sep) >= 2:
            dirnames[:] = []
    return attempts


# ---------------------------------------------------------------- server

FILES = {
    "/": ("overview.html", "text/html; charset=utf-8"),
    "/common.js": ("common.js", "text/javascript; charset=utf-8"),
}


def make_handler(artifacts_root, evidence_root):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path, _, query = self.path.partition("?")
            params = dict(p.partition("=")[::2] for p in query.split("&") if p)
            if path in FILES:
                name, kind = FILES[path]
                with open(os.path.join(HERE, name), "rb") as handle:
                    return self.send(200, kind, handle.read())
            if path.startswith("/a/"):
                with open(PAGE, "rb") as handle:
                    return self.send(200, "text/html; charset=utf-8", handle.read())
            if path == "/api/attempts":
                found = discover(artifacts_root, evidence_root)
                states = [build_state(key, *found[key]) for key in sorted(found)]
                return self.json(states)
            if path == "/api/state":
                key = unquote(params.get("attempt", ""))
                found = discover(artifacts_root, evidence_root)
                if key not in found:          # only discovered attempts; no arbitrary paths
                    return self.send(404, "text/plain; charset=utf-8", b"unknown attempt")
                return self.json(build_state(key, *found[key]))
            self.send(404, "text/plain; charset=utf-8", b"not found")

        def json(self, value):
            self.send(200, "application/json", json.dumps(value).encode("utf-8"))

        def send(self, code, kind, body):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--artifacts", default=os.path.join(ROOT, "artifacts"),
                        help="evidence archive to search for attempts (default: artifacts/)")
    parser.add_argument("--agent-evidence", default=os.environ.get("AGENT_EVIDENCE", DEFAULT_AGENT_EVIDENCE),
                        help="recorder output of running attempts (default: $AGENT_EVIDENCE or %s)" % DEFAULT_AGENT_EVIDENCE)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--list", action="store_true", help="print the discovered attempts and exit")
    parser.add_argument("--print-state", metavar="ATTEMPT", help="print one attempt's derived state as JSON and exit")
    args = parser.parse_args()

    artifacts_root = os.path.abspath(os.path.expanduser(args.artifacts))
    evidence_root = os.path.abspath(os.path.expanduser(args.agent_evidence)) if args.agent_evidence else None
    if not os.path.isdir(artifacts_root):
        sys.exit("dashboard: no such folder: %s" % args.artifacts)

    if args.list or args.print_state:
        found = discover(artifacts_root, evidence_root)
        if args.list:
            for key, (attempt_dir, records_dir) in sorted(found.items()):
                state = build_state(key, attempt_dir, records_dir)
                print("%-28s %-8s records: %s" % (key, "live" if state["live"] else "finished", os.path.relpath(records_dir)))
            return 0
        if args.print_state not in found:
            sys.exit("dashboard: unknown attempt %s (see --list)" % args.print_state)
        json.dump(build_state(args.print_state, *found[args.print_state]), sys.stdout, indent=1)
        print()
        return 0

    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(artifacts_root, evidence_root))
    print("Workflow dashboard: http://127.0.0.1:%d/  (attempts under %s; Ctrl+C to stop)"
          % (args.port, os.path.relpath(artifacts_root)))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
