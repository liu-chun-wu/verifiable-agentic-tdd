# Software Testing Final Project: Verifiable Agentic TDD

A case study on NoteGenius.

This project tests whether a coding agent can develop software test-first in a way a human can verify. The agent is Claude Code, guided by selected components of [ECC](https://github.com/affaan-m/ECC), an open-source library of agent skills and agents. The system under test is [NoteGenius](https://github.com/liu-chun-wu/NoteGenius), a Django/DRF note-taking app whose backend ships with no tests.

## Goal

**Research question:** an agent can claim it wrote tests first. Can a human verify that it did, and that the tests actually catch faults?

**Final-project goal:** evaluate one configured agentic TDD workflow on three bounded improvement slices of NoteGenius, across two subsystems (note validation and ownership), with evidence a human can check. The project measures TDD compliance, requirement coverage, structural coverage, and fault detection. It evaluates one workflow; it makes no claim that ECC outperforms another workflow.

## Workflow

Each slice runs the same loop. The human controls the start and the end; the agent works in an isolated workspace and cannot read the hidden reference.

Orange: human. Green: ECC components. Blue: project-specific checks.

```mermaid
flowchart TD
    S1["1 · Specify<br/>Human: specification and hidden reference"]
    S2["2 · Agentic TDD<br/>ECC skill: tdd-workflow<br/>RED, GREEN, refactor, local green commits"]
    S3["3 · Verify<br/>ECC skill: verification-loop"]
    S4["4 · TDD-evidence check<br/>Project check, local"]
    S5["5 · Hidden-reference evaluation<br/>Project check, local, before the push<br/>examples, properties, diff coverage"]
    S6["6 · Push, PR, summary comment<br/>Project pipeline; counts only"]
    S7["7 · CI<br/>Project checks: tests, coverage, mutation"]
    S8["8 · Review in CI<br/>ECC agents: code-reviewer, pr-test-analyzer<br/>comments on the PR; summary updated"]
    S9{"9 · Decide<br/>Human"}
    M1["Merge into main of NoteGenius-refactored<br/>Human"]

    S1 --> S2
    S2 --> S3
    S3 --> S4
    S4 --> S5
    S5 --> S6
    S6 --> S7
    S7 --> S8
    S8 --> S9
    S9 -->|"Accept"| M1
    S9 -->|"New attempt, same PR"| S2

    classDef human fill:#F3EADF,stroke:#B35F00,color:#14213D
    classDef ecc fill:#E3F1E4,stroke:#2E7D32,color:#14213D
    classDef project fill:#E7EEFA,stroke:#1F5FBF,color:#14213D
    class S1,S9,M1 human
    class S2,S3,S8 ecc
    class S4,S5,S6,S7 project
```

| Role | Responsibility |
| --- | --- |
| Human (student) | Writes specifications and hidden references, approves prompts, decides every iteration, merges |
| Implementation agent | Writes tests and code under the TDD skill; every test run is recorded with source snapshots |
| ECC review agents | Advisory review in CI, posted as PR comments, without hidden-reference results (the attempt-summary comment is outside their packet, D45); they cannot trigger new work |
| Project-specific checks | Hidden-reference tests (from a later slice also Hypothesis properties, D41), requirement mapping, coverage and diff coverage, mutation analysis, RED-order verification from snapshots |

**Key rule (decision D16):** no implementation change without an observed failing test. A test that passes before implementation stops its cycle: the behavior already exists, or the test needs revision.

## What is expected

Deliverables by the course deadline, December 29, 2026 08:00:

| Expected result | Evidence |
| --- | --- |
| Three evaluated slices across two subsystems | Specification, frozen hidden reference, tests, implementation, review record per slice |
| Every mandatory requirement has a traceable test with a checked oracle | Requirement-to-test maps with explicit denominators |
| Relevant regressions pass | Recorded regression runs |
| Statement and branch coverage for the selected modules | Coverage reports with a fixed module scope |
| Diff coverage: the agent's tests execute every production line and branch the attempt changed | `diff-coverage.json` per attempt with triage of uncovered lines (D41) |
| A mutation analysis with survivor triage for every slice, on the module it changes | mutmut results from CI and triage records |
| TDD claims backed by raw evidence | Recorder output and source snapshots for every RED and GREEN |
| GitHub Issues and PRs, final report with a Test Strategy Document, presentation and demo | Repository, `doc/`, slides |

## Current status (December 28, 2026)

| Phase | Status |
| --- | --- |
| Setup, ECC adaptation, isolation, six pilots | Done (November 17–26); pilots 04–06 verified the formal workflow on GitHub |
| Progress report | Delivered November 24 |
| S1: parent-note validation | Accepted and merged (PR #12, D50) |
| S2: note-image access | Accepted and merged (PR #14, D52) |
| S3: the note `user` field | Accepted and merged (PR #16, D54) |
| Refactoring example (`NoteViewSet`) | Merged (PR #17, D55) |
| Final report | Draft in [doc/final-report.md](doc/final-report.md); Word version after acceptance |
| Slides | In preparation |

Results of the three formal slices (one attempt each, all accepted):

| Measure | S1 | S2 | S3 |
| --- | --- | --- | --- |
| Valid RED before any code change / behavior tests | 10 / 10 | 10 / 10 | 7 / 7 |
| Hidden reference on the candidate | 27 / 27 | 28 / 28 | 22 / 22 |
| Mandatory reference rows matched by an agent test | 18 / 19 | 19 / 19 | 13 / 13 |
| Mutation score, changed functions, after triage | 24 / 25 | 5 / 5 | 19 / 19 |
| Diff coverage (statements) | 16 / 16 | 3 / 3 | 1 / 1 |
| Agent session | 5 min 14 s, $1.91 | 5 min 31 s, $2.07 | 4 min 33 s, $1.60 |

The suite on `main` of `NoteGenius-refactored` grew from 0 to 91 tests. Found and not fixed: the users endpoint lets a logged-out caller read plain-text passwords, change them, and delete users (D51). Every known limitation is listed in the slice's `human-review.md` and in the final report.

## How to run

### 1. Run the NoteGenius test suite

Needs Python 3.11 and Git. The test settings use SQLite in memory and no external services.

```bash
git clone https://github.com/liu-chun-wu/NoteGenius-refactored.git
cd NoteGenius-refactored
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.lock.txt
cd backend
../.venv/bin/python manage.py check --settings=Test.settings_test
../.venv/bin/python -m pytest -q
```

Expected: `91 passed`. Coverage of the fixed scope, as in CI:

```bash
../.venv/bin/python -m coverage run --branch --source=app01 -m pytest -q
../.venv/bin/python -m coverage report --show-missing --include='app01/models.py,app01/serializers.py,app01/views.py,app01/permissions.py'
```

### 2. Run the released hidden references against `main`

From `NoteGenius-refactored/backend`, with this repository cloned next to it (`git clone https://github.com/liu-chun-wu/verifiable-agentic-tdd.git`):

```bash
mkdir -p reference_tests && touch reference_tests/__init__.py
cp ../../verifiable-agentic-tdd/operator/released-references/slice-0{1,2,3}/test_reference_slice_0*.py reference_tests/
../.venv/bin/python -m pytest app01 reference_tests -q
```

Expected: `168 passed` (91 tests plus 27, 28, and 22 reference tests). `pytest.ini` collects only `app01`, so name both paths.

### 3. Replay a slice: GREEN, then RED

From this repository's root; needs no AI service. The script extracts the frozen candidate, runs the full suite, then reverts only the implementation change and reruns the agent's tests:

```bash
NOTEGENIUS_PY=/path/to/NoteGenius-refactored/.venv/bin/python \
  operator/demo-replay.sh artifacts/slice-03/attempt-01 app01/tests/agent/slice_03
```

Expected: `91 passed`, then `8 failed, 28 passed` with the failing test names. Other attempts: `artifacts/slice-01/attempt-01 app01/tests/agent/slice_01` (10 failed), `artifacts/slice-02/attempt-01 app01/tests/agent/slice_02` (10 failed), `artifacts/pilot/pilot-02 app01/tests/agent/pilot_02` (6 failed). Without `NOTEGENIUS_PY`, the script uses `~/ngtdd-workspace/NoteGenius/.venv/bin/python`.

### 4. Browse the evidence

Run `operator/dashboard/server.py --offline` (Python 3 standard library only) and open `http://127.0.0.1:8765/` to replay each attempt's stages, RED/GREEN grid, hidden-reference result, coverage, and mutation. Each attempt folder under `artifacts/` is listed in [Structure.md](Structure.md).

### 5. Run a new agent attempt

A new attempt needs Claude Code with a Claude subscription, the isolated workspace, and the operator procedures in [doc/detailed-execution-guide.md](doc/detailed-execution-guide.md) (Procedures A–K; launch command in each attempt's `launch-command.sh`, post-run pipeline `operator/run-pipeline.py`).

## Quick start

| To | Go to |
| --- | --- |
| Understand the design | [doc/project-design.md](doc/project-design.md) |
| See the schedule and success criteria | [doc/project-execution-plan.md](doc/project-execution-plan.md) |
| Follow the procedures | [doc/detailed-execution-guide.md](doc/detailed-execution-guide.md) |
| Read the results | [doc/final-report.md](doc/final-report.md) (final report draft); [doc/progress-report/progress-report.md](doc/progress-report/progress-report.md) (pilots) |
| Find a file or folder | [Structure.md](Structure.md) |
| Track attempts and agent status | Run `operator/dashboard/server.py` (add `--offline` for a demo without network), then open `http://127.0.0.1:8765/`: running attempts first, finished ones with Open and Replay; formal attempts also show their GitHub PR and CI |
| Read these documents as one HTML page | Run `operator/build-docs.py` (needs pandoc and Chrome), then open `doc/html/index.html` |
| Check a decision | [operator/decisions.md](operator/decisions.md) |
