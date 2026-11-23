#!/usr/bin/env python3
"""Freeze an agent attempt (guide Procedure F5) following the CLAUDE.md retention policy.

Usage: freeze-attempt.py ATTEMPT_ID ARTIFACT_DIR [--start SHA]

Without --start (pilots): the baseline is the workspace HEAD and the candidate is the working tree.
With --start (formal attempts, decisions D30 and D33): the agent committed its work locally, so the
baseline is the attempt's start commit and the frozen candidate is HEAD, the agent's last commit.
The candidate diff and archive come from that commit; uncommitted changes are kept separately in
uncommitted.diff and reported. Start and candidate SHAs go to freeze-record.json and, when present,
run-manifest.json (starting_revision, candidate_revision_or_snapshot).

- Copies the workspace evidence (.agent-evidence/ATTEMPT_ID) to ARTIFACT_DIR/agent-records,
  verifies the copy by hash, and deletes the workspace copy.
- Packs the recorder's before/ and after/ directories, then replaces them with a change index
  (index-snapshots.py --slim): CHANGES.md, EDITS.md, changes/*.diff, and file-versions/ holding
  only versions that differ from the baseline commit, after a verified rebuild of every snapshot.
- Archives the candidate (tracked diff against the baseline commit and the backend tree).
- Compares installed configuration with ARTIFACT_DIR/installed-config.sha256.
- Writes the results into ARTIFACT_DIR/freeze-record.json.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

# NGTDD_WORKSPACE overrides the workspace path (used for rehearsals in a scratch clone).
WS = Path(os.environ.get("NGTDD_WORKSPACE", Path.home() / "ngtdd-workspace/NoteGenius"))
EXCLUDE = {"__pycache__", ".pytest_cache", ".cc-writes", ".coverage"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tree_hashes(root):
    return {str(p.relative_to(root)): sha(p.read_bytes()) for p in sorted(root.rglob("*")) if p.is_file()}


def pack_snapshots(base, archive):
    dirs = sorted(p for p in base.glob("*/*") if p.is_dir() and p.name in ("before", "after"))
    loose = {str(f.relative_to(base)): sha(f.read_bytes()) for d in dirs for f in d.rglob("*") if f.is_file()}
    with tarfile.open(archive, "w:gz") as t:
        for d in dirs:
            t.add(d, arcname=str(d.relative_to(base)))
    with tarfile.open(archive, "r:gz") as t:
        packed = {m.name: sha(t.extractfile(m).read()) for m in t.getmembers() if m.isfile()}
    if packed != loose:
        sys.exit(f"snapshot verification failed for {base}")
    for d in dirs:
        shutil.rmtree(d)
    return len(loose)


def git(*args, text=True):
    return subprocess.run(["git", "-C", str(WS), *args], capture_output=True, text=text, check=True).stdout


def main():
    args = sys.argv[1:]
    start = None
    if "--start" in args:
        i = args.index("--start")
        start = args[i + 1]
        del args[i:i + 2]
    attempt, out = args[0], Path(args[1]).resolve()
    src = WS / ".agent-evidence" / attempt
    dst = out / "agent-records"
    if not src.is_dir() or dst.exists():
        sys.exit("missing workspace evidence or agent-records already exists")
    record = {"attempt_id": attempt}

    shutil.copytree(src, dst)
    if tree_hashes(src) != tree_hashes(dst):
        sys.exit("copy verification failed")
    record["agent_records_copy_verified_files"] = len(tree_hashes(dst))
    shutil.rmtree(src)

    record["packed_snapshot_files"] = pack_snapshots(dst, out / "agent-records-snapshots.tar.gz")
    untracked = git("ls-files", "--others", "--exclude-standard", "backend").split()
    untracked = [f for f in untracked if not EXCLUDE.intersection(Path(f).parts)]
    if start is None:
        record["baseline_commit"] = git("rev-parse", "HEAD").strip()
        (out / "candidate-tracked.diff").write_bytes(git("diff", "HEAD", text=False))
        record["untracked_candidate_files"] = untracked
        with tarfile.open(out / "candidate-backend.tar", "w") as t:
            for name in ["backend", "tools", "requirements-test.in", "requirements-test.lock.txt"]:
                t.add(WS / name, arcname=name,
                      filter=lambda m: None if EXCLUDE.intersection(Path(m.name).parts) else m)
    else:
        record["baseline_commit"] = record["start_sha"] = git("rev-parse", start).strip()
        record["candidate_sha"] = git("rev-parse", "HEAD").strip()
        record["agent_commits"] = git("log", "--format=%H %s", f"{start}..HEAD").splitlines()
        (out / "candidate-tracked.diff").write_bytes(git("diff", start, "HEAD", text=False))
        uncommitted = git("diff", "HEAD", text=False)
        if uncommitted:
            (out / "uncommitted.diff").write_bytes(uncommitted)
        record["uncommitted_changes"] = bool(uncommitted)
        record["untracked_files_outside_candidate"] = untracked
        subprocess.run(["git", "-C", str(WS), "archive", "--format=tar", "-o", str(out / "candidate-backend.tar"),
                        "HEAD", "backend", "tools", "requirements-test.in", "requirements-test.lock.txt"], check=True)
    installed = {}
    for line in (out / "installed-config.sha256").read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and not parts[1].startswith("/") and parts[0] != "baseline_commit":
            installed[parts[1]] = parts[0]
    current = {f: sha((WS / f).read_bytes()) for f in installed}
    record["post_run_config_check"] = {"files_checked": sorted(installed), "matches_installed": current == installed}

    # Replace the full snapshot archive with a change index and stored versions (verified rebuild).
    index = subprocess.run([sys.executable, str(Path(__file__).with_name("index-snapshots.py")), str(out),
                            record["baseline_commit"], "--slim"], capture_output=True, text=True)
    if index.returncode != 0:
        sys.exit(f"index-snapshots failed; full archive kept:\n{index.stdout}{index.stderr}")
    record["snapshot_index"] = json.loads(index.stdout)

    record["frozen_hashes"] = {name: sha((out / name).read_bytes()) for name in
                               ["candidate-backend.tar", "candidate-tracked.diff", "transcript.jsonl",
                                "agent-records/file-versions/MANIFEST.json"]}
    (out / "freeze-record.json").write_text(json.dumps(record, indent=2) + "\n")
    manifest = out / "run-manifest.json"
    if start is not None and manifest.exists():
        m = json.loads(manifest.read_text())
        m["starting_revision"], m["candidate_revision_or_snapshot"] = record["start_sha"], record["candidate_sha"]
        manifest.write_text(json.dumps(m, indent=2) + "\n")
    print(json.dumps({k: v for k, v in record.items() if k != "frozen_hashes"}, indent=2))


if __name__ == "__main__":
    main()
