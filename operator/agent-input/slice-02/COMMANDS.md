# Command sheet: S2 attempt-01 (specification S2 v1)

Run every command from `backend/`. The shell starts in the repository root; run `cd backend` once, and the shell stays there for later commands. The Python virtual environment is already active (`python` is Python 3.11 with Django 5.1.7, DRF 3.16.0, pytest, pytest-django, and coverage). Use these command forms exactly; other shell commands are denied by the session's permission rules. Use the Read, Write, and Edit tools for file work; `ls` and `grep` are allowed for searching.

## Locations

| Item | Path (relative to `backend/`) |
| --- | --- |
| Specification | `../.agent-input/specification.md` |
| New tests | `app01/tests/agent/slice_02/` (create the package: an empty `__init__.py` and `test_note_image_access.py`) |
| Evidence records | `../.agent-evidence/slice-02/attempt-01/<record-name>/` (created by the recorder) |
| Cycle log | `../.agent-evidence/slice-02/attempt-01/tdd-log.jsonl` (write with the Write/Edit tools) |
| Final report | `../.agent-evidence/slice-02/attempt-01/attempt-report.md` |

Existing tests: `app01/tests/characterization/` and `app01/tests/agent/slice_01/` (must keep passing). Do not edit them.

## Workflow gate

1. **Tests first, for every requirement.** Write tests for every requirement and stated definition in the specification before changing any implementation file.
2. **RED gate.** Record a RED run for each test, still before any implementation change. Classify each one.
3. **Stop rule.** A test that passes at the RED gate stops its requirement's cycle. If the behavior already exists, log the test as `characterization`. If the test is inadequate, revise it and record a new RED. Never change implementation code for a requirement without an observed valid RED.
4. **Implement** only after every requirement has a recorded classification, and only for requirements with a valid RED.
5. **GREEN, refactor, regression** for the implemented requirements.
6. **Commit green states locally.** After GREEN and a passing regression run, commit the tests and the implementation. Commit again after a refactor that keeps the regression passing. Never commit a state with failing tests. Everything to be evaluated must be committed before you finish.

The recorder's `before/` snapshot of every RED record must show unchanged implementation files. The evaluator checks this.

## Recorder

`python ../tools/record_command.py ../.agent-evidence/slice-02/attempt-01/<record-name> -- <command>`

The recorder saves the output, exit code, and before/after source snapshots. It refuses a record name that already exists, so use a new name for every run.

Record names: `<REQ>-<NN>-red`, `<REQ>-<NN>-green`, `<REQ>-<NN>-refactor`, where `<REQ>` is the requirement ID without the prefix (for example `R1-01-red`). Whole-suite runs are `regression-<NN>`. Repeated runs add a suffix such as `-retry1`.

## Commands

| Purpose | Command |
| --- | --- |
| RED / GREEN for one test | `python ../tools/record_command.py ../.agent-evidence/slice-02/attempt-01/R1-01-red -- python -m pytest app01/tests/agent/slice_02/test_note_image_access.py::TEST_NAME -q` |
| Regression (full suite) | `python ../tools/record_command.py ../.agent-evidence/slice-02/attempt-01/regression-01 -- python -m pytest -q` |
| Unrecorded quick check (never as RED or GREEN evidence) | `python -m pytest <selection> -q` |
| verify-check | `python ../tools/record_command.py ../.agent-evidence/slice-02/attempt-01/verify-check -- python manage.py check --settings=Test.settings_test` |
| verify-coverage (run) | `python ../tools/record_command.py ../.agent-evidence/slice-02/attempt-01/verify-coverage-run -- python -m coverage run -m pytest -q` |
| verify-coverage (report) | `python ../tools/record_command.py ../.agent-evidence/slice-02/attempt-01/verify-coverage-report -- python -m coverage report -m` |
| Diff review | `git status --short` and `git diff --stat` |
| Stage files for a commit | `git add backend/app01/` (or name the files) |
| Commit a green state | `git commit -m "feat(note-images): <summary>" -m "Agent: Claude Code, S2 attempt-01"` |
| Check the commits | `git log --oneline -5` |

Only recorded runs count as evidence. Do not edit files while a recorded command runs.

Commits stay local: you work on the branch `slice-02-note-image-access`, and the operator pushes after the attempt. Never stage `.agent-input/` or `.agent-evidence/`; they are ignored.

## Cycle log format

Append one JSON object per line to `tdd-log.jsonl`, one per test:

```json
{"test_id": "app01/tests/agent/slice_02/test_note_image_access.py::test_name", "requirement_ids": ["S2-R1"], "kind": "behavior-development", "red_record": "R1-01-red", "red_classification": "valid-behavioral-failure", "red_reason": "...", "written_before_first_implementation_change": true, "implementation_change_summary": "...", "green_record": "R1-01-green", "refactor_summary_or_reason_skipped": "...", "regression_record": "regression-01"}
```

| Field | Allowed values |
| --- | --- |
| `kind` | `behavior-development` (valid RED, then implementation), `characterization` (passed at the RED gate; behavior already exists), `post-implementation` (written after implementation began; no RED) |
| `red_classification` | `valid-behavioral-failure`, `already-green`, `invalid-environment-failure`, `unverified` |

A revised test keeps its earlier records; log the revision and its new RED record.

## Sandbox note

Inside this session, `git status` may list untracked dotfiles in the repository root (`.bashrc`, `.zshrc`, `.gitconfig`, `.mcp.json`, `.idea`, `.vscode`, and similar). They are placeholders created by the command sandbox and do not exist in the repository. Ignore them in the diff review.
