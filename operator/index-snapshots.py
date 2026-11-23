#!/usr/bin/env python3
"""Index and slim the recorder snapshots of a frozen attempt.

Usage: index-snapshots.py ARTIFACT_DIR BASE [--records DIR] [--archive FILE] [--no-index] [--slim]

BASE is a git commit in the NoteGenius workspace, or a frozen candidate .tar (paths under backend/).
Defaults: --records agent-records, --archive agent-records-snapshots.tar.gz. --no-index skips
CHANGES.md, EDITS.md, and changes/ (used for operator evaluation records).

Reads ARTIFACT_DIR/agent-records-snapshots.tar.gz and the command.json of every record in
ARTIFACT_DIR/agent-records/. Unchanged files are identical to BASE_COMMIT (a commit in the
NoteGenius workspace, paths under backend/). Writes into ARTIFACT_DIR/agent-records/:

  CHANGES.md          one row per recorded run: files changed since the previous run
  changes/NN-*.diff   one unified diff per change, in run order
  file-versions/      every file version that differs from BASE_COMMIT, stored once by SHA-256,
                      with MANIFEST.json (base commit, path of each stored version)
  EDITS.md            every Write/Edit tool call of the agent, from ARTIFACT_DIR/transcript.jsonl

Before slimming, every record's before/after snapshot is rebuilt from BASE_COMMIT plus
file-versions/ and checked against the hashes in command.json. With --slim, and only if every
check passes, the full snapshot archive is deleted.
"""
import difflib
import hashlib
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

# NGTDD_WORKSPACE overrides the workspace path (used for rehearsals in a scratch clone).
WS = Path(os.environ.get("NGTDD_WORKSPACE", Path.home() / "ngtdd-workspace/NoteGenius"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def kind(path):
    if "/tests/" in f"/{path}" or Path(path).name.startswith("test_") or Path(path).name == "conftest.py":
        return "test"
    if path.startswith("app01/") and "migrations" not in path:
        return "implementation"
    return "other"


def text(data):
    try:
        return data.decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        return [f"<binary, sha256 {sha(data)}>\n"]


def option(name, default):
    args = sys.argv[3:]
    return args[args.index(name) + 1] if name in args else default


def main():
    att = Path(sys.argv[1]).resolve()
    base_commit = sys.argv[2]
    slim = "--slim" in sys.argv[3:]
    no_index = "--no-index" in sys.argv[3:]
    records_dir = att / option("--records", "agent-records")
    archive = att / option("--archive", "agent-records-snapshots.tar.gz")
    base_tar = None
    if base_commit.endswith(".tar"):
        with tarfile.open(base_commit) as t:
            base_tar = {m.name[len("backend/"):]: t.extractfile(m).read()
                        for m in t.getmembers() if m.isfile() and m.name.startswith("backend/")}

    records = []
    for cj in sorted(records_dir.glob("*/command.json")):
        c = json.loads(cj.read_text())
        records.append((c["started_at"], cj.parent.name, c))
    records.sort()

    snap = {}
    with tarfile.open(archive, "r:gz") as t:
        for m in t.getmembers():
            if not m.isfile():
                continue
            rec, phase, rel = m.name.lstrip("./").split("/", 2)
            snap[(rec, phase, rel)] = t.extractfile(m).read()

    base_cache = {}

    def base(rel):
        if base_tar is not None:
            return base_tar.get(rel)
        if rel not in base_cache:
            r = subprocess.run(["git", "-C", str(WS), "show", f"{base_commit}:backend/{rel}"], capture_output=True)
            base_cache[rel] = r.stdout if r.returncode == 0 else None
        return base_cache[rel]

    # 1. Archive content must match command.json hashes.
    for _, rec, c in records:
        for phase in ("before", "after"):
            for rel, h in c[phase].items():
                data = snap.get((rec, phase, rel))
                if data is None or sha(data) != h:
                    sys.exit(f"archive does not match command.json: {rec}/{phase}/{rel}")

    # 2. Store every non-baseline version once.
    store_dir = records_dir / "file-versions"
    store_dir.mkdir(exist_ok=True)
    manifest = {"base": Path(base_commit).name if base_tar is not None else base_commit,
                "base_kind": "candidate archive" if base_tar is not None else "git commit",
                "base_prefix": "backend/", "versions": {}}
    for (rec, phase, rel), data in snap.items():
        b = base(rel)
        if b is not None and sha(b) == sha(data):
            continue
        h = sha(data)
        (store_dir / f"{h}{Path(rel).suffix}").write_bytes(data)
        manifest["versions"].setdefault(h, sorted(set(manifest["versions"].get(h, [])) | {rel}))
    (store_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")

    # 3. Rebuild every snapshot from base + store and verify.
    def rebuild(rel, h):
        stored = store_dir / f"{h}{Path(rel).suffix}"
        return stored.read_bytes() if stored.exists() else base(rel)

    checked = 0
    for _, rec, c in records:
        for phase in ("before", "after"):
            for rel, h in c[phase].items():
                data = rebuild(rel, h)
                if data is None or sha(data) != h:
                    sys.exit(f"rebuild failed: {rec}/{phase}/{rel}; archive kept")
                checked += 1

    if no_index:
        result = {"records": len(records), "snapshot_files_verified": checked,
                  "stored_versions": len(manifest["versions"])}
        if slim:
            archive.unlink()
            result["archive_removed"] = archive.name
        print(json.dumps(result, indent=2))
        return

    # 4. Change index and diffs.
    changes_dir = records_dir / "changes"
    changes_dir.mkdir(exist_ok=True)
    rows, n = [], 0

    def write_diff(label, old, new, paths):
        nonlocal n
        name = f"{n:02d}-{label}.diff"
        lines = []
        for rel in paths:
            a = text(rebuild(rel, old[rel])) if rel in old else []
            b = text(rebuild(rel, new[rel])) if rel in new else []
            lines += difflib.unified_diff(a, b, f"a/backend/{rel}", f"b/backend/{rel}")
        (changes_dir / name).write_text("".join(lines))
        n += 1
        return name

    base_state = {}
    first_before = records[0][2]["before"]
    for rel in first_before:
        b = base(rel)
        if b is not None:
            base_state[rel] = sha(b)
    pre = sorted(rel for rel, h in first_before.items() if base_state.get(rel) != h)
    if pre:
        old = {rel: base_state[rel] for rel in pre if rel in base_state}
        rows.append(("before first run", "-", "-", pre, write_diff("before-first-run", old, first_before, pre)))
    prev = first_before
    for started, rec, c in records:
        since = sorted(rel for rel in set(prev) | set(c["before"]) if prev.get(rel) != c["before"].get(rel))
        during = sorted(rel for rel in set(c["before"]) | set(c["after"]) if c["before"].get(rel) != c["after"].get(rel))
        diff = write_diff(rec, prev, c["before"], since) if since else ""
        rows.append((started[11:19], rec, str(c["exit_code"]), since, diff, during))
        prev = c["after"]

    out = [f"# Changes by recorded run\n\nBaseline: commit `{base_commit}` (paths under `backend/`). "
           f"Each row lists the files whose content changed since the previous recorded run, "
           f"so it shows what the agent edited between test runs. Diffs are in `changes/`.\n\n",
           "| Time (UTC) | Run | Exit | Files changed since previous run | Diff |\n| --- | --- | --- | --- | --- |\n"]
    for row in rows:
        time, rec, code, files, diff = row[:5]
        during = row[5] if len(row) > 5 else []
        cell = "<br>".join(f"`{f}` ({kind(f)})" for f in files) or "none"
        if during:
            cell += "<br>**changed during the run:** " + ", ".join(f"`{f}`" for f in during)
        out.append(f"| {time} | {rec} | {code} | {cell} | {f'`changes/{diff}`' if diff else ''} |\n")
    (records_dir / "CHANGES.md").write_text("".join(out))

    # 5. Edit log from the transcript.
    transcript = att / "transcript.jsonl"
    edits, pending, next_runs = [], [], []
    if transcript.exists():
        for line in transcript.read_text().splitlines():
            e = json.loads(line)
            if e.get("type") != "assistant":
                continue
            for item in e["message"].get("content", []):
                if item.get("type") != "tool_use":
                    continue
                inp = item["input"]
                if item["name"] in ("Write", "Edit", "MultiEdit"):
                    path = str(inp.get("file_path", "")).replace(str(WS) + "/", "")
                    if item["name"] == "Write":
                        detail = f"wrote {len(str(inp.get('content', '')).splitlines())} lines"
                    else:
                        old = str(inp.get("old_string", "")).count("\n") + 1
                        new = str(inp.get("new_string", "")).count("\n") + 1
                        detail = f"replaced {old} lines with {new}"
                    pending.append(len(edits))
                    edits.append([item["name"], path, detail, ""])
                elif item["name"] == "Bash" and "record_command.py" in str(inp.get("command", "")):
                    cmd = str(inp["command"])
                    rec = cmd.split(".agent-evidence/")[1].split()[0].split("/", 1)[-1] if ".agent-evidence/" in cmd else "?"
                    for i in pending:
                        edits[i][3] = rec
                    pending = []
    log = ["# Agent edit log\n\nEvery `Write`/`Edit` tool call of the implementation agent, in transcript order, "
           "with the next recorded run that followed it. Source: `../transcript.jsonl`.\n\n",
           "| # | Tool | File | Change | Next recorded run |\n| --- | --- | --- | --- | --- |\n"]
    for i, (tool, path, detail, nxt) in enumerate(edits, 1):
        log.append(f"| {i} | {tool} | `{path}` | {detail} | {nxt or 'none'} |\n")
    (records_dir / "EDITS.md").write_text("".join(log))

    result = {"records": len(records), "snapshot_files_verified": checked,
              "stored_versions": len(manifest["versions"]), "change_rows": len(rows), "edits": len(edits)}
    if slim:
        archive.unlink()
        result["archive_removed"] = archive.name
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
