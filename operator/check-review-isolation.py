#!/usr/bin/env python3
"""Isolation check of the CI review transcripts (decision D45, rule 4).

Usage: check-review-isolation.py ATTEMPT_DIR [--reviewers code-reviewer pr-test-analyzer]

Reads ATTEMPT_DIR/review-<reviewer>.jsonl (the transcript downloaded from the CI review job) and checks
that the reviewer could not have seen anything outside its review packet, such as the attempt-summary
comment on the PR:
  tools_read_only     the session started with exactly the tool list ["Read"] and no MCP servers
  calls_read_only     every tool call is Read
  reads_inside_packet every Read path lies inside <session cwd>/packet/ (the agent's own
                      <cwd>/.claude/ configuration is allowed and listed separately)
Writes ATTEMPT_DIR/review-isolation.json and exits 1 when a check fails. A failure is a finding
against that review; it never stops or changes the attempt.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REVIEWERS = ["code-reviewer", "pr-test-analyzer"]


def check(transcript):
    init, calls, paths = None, Counter(), []
    for line in transcript.read_text().splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "system" and event.get("subtype") == "init" and init is None:
            init = event
        for part in (event.get("message") or {}).get("content") or []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                calls[part.get("name")] += 1
                args = part.get("input") or {}
                path = args.get("file_path") or args.get("path")
                if path:
                    paths.append(path)
    if init is None:
        return {"transcript": transcript.name, "error": "no init event", "pass": False}
    cwd = init.get("cwd", "").rstrip("/")
    packet, own = cwd + "/packet/", cwd + "/.claude/"
    outside = sorted({p for p in paths if not p.startswith(packet) and not p.startswith(own)})
    own_reads = sorted({p for p in paths if p.startswith(own)})
    result = {
        "transcript": transcript.name,
        "session_cwd": cwd,
        "tools": init.get("tools"),
        "mcp_servers": init.get("mcp_servers"),
        "tool_calls": dict(calls),
        "read_paths": len(paths),
        "own_configuration_reads": own_reads,
        "reads_outside_packet": outside,
        "checks": {
            "tools_read_only": init.get("tools") == ["Read"] and not init.get("mcp_servers"),
            "calls_read_only": set(calls) <= {"Read"},
            "reads_inside_packet": not outside,
        },
    }
    result["pass"] = all(result["checks"].values())
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("attempt_dir", type=Path)
    ap.add_argument("--reviewers", nargs="+", default=REVIEWERS)
    a = ap.parse_args()
    results = {}
    for name in a.reviewers:
        path = a.attempt_dir / f"review-{name}.jsonl"
        results[name] = check(path) if path.exists() else {"transcript": path.name, "error": "missing", "pass": False}
    out = {"decision": "D45 rule 4", "reviewers": results, "pass": all(r["pass"] for r in results.values())}
    (a.attempt_dir / "review-isolation.json").write_text(json.dumps(out, indent=2) + "\n")
    for name, r in results.items():
        print(f"{name}: {'pass' if r['pass'] else 'FAIL'}  tools={r.get('tools')} calls={r.get('tool_calls')} "
              f"outside={r.get('reads_outside_packet', r.get('error'))}")
    sys.exit(0 if out["pass"] else 1)


if __name__ == "__main__":
    main()
