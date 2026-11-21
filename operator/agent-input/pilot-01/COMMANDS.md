# Command sheet: PILOT-01

Run every command from `backend/`. The Python virtual environment is already active (`python` is Python 3.11 with Django 5.1.7, DRF 3.16.0, pytest, pytest-django, and coverage). Use these command forms exactly; other shell commands are denied by the session's permission rules. Use the Read, Write, and Edit tools for file work; `ls` and `grep` are allowed for searching. Commands start in the repository root: prefix them with `cd backend && `.

## Locations

| Item | Path (relative to `backend/`) |
| --- | --- |
| Specification | `../.agent-input/specification.md` |
| New tests | `app01/tests/agent/pilot_01/` (create it with an `__init__.py`) |
| Evidence records | `../.agent-evidence/pilot-01/<record-name>/` (created by the recorder) |
| Cycle log | `../.agent-evidence/pilot-01/tdd-log.jsonl` (write with the Write/Edit tools) |
| Final report | `../.agent-evidence/pilot-01/attempt-report.md` |

Existing tests: `app01/tests/characterization/` (must keep passing). Do not edit them.

## Recorder

`python ../tools/record_command.py ../.agent-evidence/pilot-01/<record-name> -- <command>`

The recorder saves the output, exit code, and before/after source snapshots. It refuses a record name that already exists, so use a new name for every run. Record names: `C<NN>-red`, `C<NN>-green`, `C<NN>-refactor`, `C<NN>-regression`, with a suffix such as `-retry1` for repeated runs.

## Commands

| Purpose | Command |
| --- | --- |
| RED / GREEN for one test | `python ../tools/record_command.py ../.agent-evidence/pilot-01/C01-red -- python -m pytest app01/tests/agent/pilot_01/test_duplicate_tags.py::TEST_NAME -q` |
| Regression (full suite) | `python ../tools/record_command.py ../.agent-evidence/pilot-01/C01-regression -- python -m pytest -q` |
| Unrecorded quick check | `python -m pytest <selection> -q` |
| verify-check | `python ../tools/record_command.py ../.agent-evidence/pilot-01/verify-check -- python manage.py check --settings=Test.settings_test` |
| verify-coverage (run) | `python ../tools/record_command.py ../.agent-evidence/pilot-01/verify-coverage-run -- python -m coverage run -m pytest -q` |
| verify-coverage (report) | `python ../tools/record_command.py ../.agent-evidence/pilot-01/verify-coverage-report -- python -m coverage report -m` |
| Diff review | `git status --short` and `git diff --stat` |

Only recorded runs count as evidence. Do not edit files while a recorded command runs.

## Cycle log format

Append one JSON object per line to `tdd-log.jsonl` for every behavior-development cycle:

```json
{"cycle_id": "C01", "kind": "behavior-development", "public_requirement_ids": ["P1-R1"], "test_ids": ["app01/tests/agent/pilot_01/test_duplicate_tags.py::test_name"], "red_record": "C01-red", "red_classification": "valid-behavioral-failure", "red_reason": "...", "implementation_change_summary": "...", "green_record": "C01-green", "refactor_summary_or_reason_skipped": "...", "regression_record": "C01-regression"}
```

Allowed `red_classification` values: `valid-behavioral-failure`, `already-green`, `invalid-environment-failure`, `unverified`. A test of behavior that already works uses `"kind": "characterization"`.

## Sandbox note

Inside this session, `git status` may list untracked dotfiles in the repository root (`.bashrc`, `.zshrc`, `.gitconfig`, `.mcp.json`, `.idea`, `.vscode`, and similar). They are placeholders created by the command sandbox and do not exist in the repository. Ignore them in the diff review.
