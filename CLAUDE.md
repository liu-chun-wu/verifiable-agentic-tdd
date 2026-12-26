# Repository instructions

This repository holds the plans, ECC adaptations, operator controls, and preserved evidence for the NoteGenius agentic-TDD project. See `README.md` for the goal and workflow, `Structure.md` for the folder layout, and `doc/detailed-execution-guide.md` for procedures.

## File retention policy

Keep a file in the repository only when it is evidence, configuration, a reusable tool, or a document. Every reported result must point to a kept file.

### Keep

| Kind | Examples |
| --- | --- |
| Documents | `doc/`, `README.md`, `Structure.md`, `operator/decisions.md`, specifications, `human-review.md` |
| Configuration that shaped a run | `ecc-adapted/`, `operator/*-settings.json`, `operator/prompts/`, `operator/agent-input/` |
| Reusable tools | Scripts that a procedure runs again, such as `operator/build-review-packet.sh`, `operator/freeze-attempt.py`, and `operator/demo-replay.sh` |
| Raw evidence of recorded runs | `output.log` and `command.json` of every recorder run, agent and review transcripts (`*.jsonl`), cycle logs, attempt reports, frozen candidate archives and diffs |
| Derived results | `run-manifest.json`, `test-requirement-map.json`, coverage JSON and text reports |
| Agent snapshot index | `agent-records/CHANGES.md`, `EDITS.md`, `changes/*.diff`, and `file-versions/` (only file versions that differ from the baseline commit) |
| Evaluation file versions | `evaluation/file-versions/`: only file versions that differ from the frozen candidate archive |
| Packed snapshots | One `.tar.gz` per evidence group without file versions (baseline records; private reference runs) |

Raw logs of recorded runs are evidence. Keep them unedited, including failed and invalid attempts.

### Do not keep

| Kind | Action |
| --- | --- |
| One-time scripts (probes, ad-hoc checks, migrations of evidence) | Write them in the session scratchpad; record their results in a kept document |
| Duplicate copies of evidence | Verify the copy by hash, then delete the duplicate |
| Loose `before/` and `after/` snapshot directories | Pack them at freeze time, verify each packed file against its loose copy, then delete the loose directories |
| Full agent snapshot archives | `operator/index-snapshots.py --slim` replaces them after rebuilding every snapshot from the baseline commit plus `file-versions/` and matching every hash in `command.json` |
| Hash lists, timestamps, or exit-status files that only restate a value | Fold the value into `run-manifest.json` or `source-record.md` |
| Empty files (for example empty `stderr` captures) | Delete them |
| Binary tool databases (`.coverage`) | Point `COVERAGE_FILE` at a temporary directory; keep the JSON and text reports |
| Regenerable archives (for example `upstream-source.tar`) | Ignore them in git; keep their SHA-256 and the command that regenerates them |
| Canary token files after the check | Delete them; the token and path stay in `canary-ids.txt.operator-only` |
| Python caches, pytest caches, Claude Code `.cc-writes/` staging | Ignored in `.gitignore` |

Before deleting anything under `artifacts/`, confirm it is a verified duplicate or a restated value, and record what replaced it.

### Hidden references

`operator/references/` is git-ignored so hidden references cannot be pushed early. It also holds the records of every evaluation run that executes a hidden reference (`operator/references/evaluations/<slice>-<attempt>/`, written by `operator/evaluate-attempt.sh`); `artifacts/` receives only `reference-summary.json` with pass/fail counts.

Release a reference only after every implementation attempt that uses it has finished: move it unchanged to `operator/released-references/<id>/` (tracked), add a `RELEASE.md` with its hashes, and record the release in `operator/decisions.md`. The ignore line stays for unreleased references. Example: `operator/released-references/pilot-01/` (D20).

### Agent workspaces

Agent workspaces live outside this repository under `~/ngtdd-workspace/`. Never copy files from `operator/` into them, apart from the approved specification and command sheet for the current attempt.
