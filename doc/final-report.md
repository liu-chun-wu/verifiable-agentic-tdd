# Verifiable Agentic TDD: A Case Study on NoteGenius

**Final Report — Software Testing Final Project**

| | |
| --- | --- |
| Team | Group 5 (single member) |
| Member | [Full name], [Student ID] |
| Category | Category 3: Test-Driven Development (own project), with the optional theme of AI-assisted software testing |
| Project repository | <https://github.com/liu-chun-wu/software_testing_final_project> (plans, decisions, tools, evidence) |
| Implementation repository | <https://github.com/liu-chun-wu/NoteGenius-refactored> (code, Issues, pull requests, CI) |
| Date | December 28, 2026 |

## Executive Summary

AI coding agents now write tests and code, and they often report that they "followed TDD". This project asked whether a human can check that claim and the quality of the resulting tests from evidence alone. I built a verifiable agentic TDD workflow around Claude Code and four adapted components of the open-source ECC toolkit, and I applied it to NoteGenius, a Django note-taking application that started with zero automated tests. The workflow has a human-approved specification, a hidden reference test suite the agent cannot read, a recorded RED gate, and CI with coverage, mutation testing, and two LLM reviewers. In three formal slices, the agent fixed three real authorization and data-integrity defects that I confirmed on the original code: cross-user parent links and loops in the note tree (S1), cross-user access to note images (S2), and moving a note to another user through the writable `user` field (S3). Every slice passed the RED gate: 27 behavior tests failed for the right reason before any implementation change, and 40 tests that already passed were logged as characterization. The candidates passed 77 of 77 hidden reference tests (50 of 51 mandatory rows were also matched by an agent test), killed 48 of 49 non-equivalent mutants in the changed functions, and covered every changed statement. The suite grew from 0 to 91 tests while production code grew by 35 lines. That suite then let me remove 20 lines of redundant ownership checks with no behavior change. The study also found one critical defect that stays unfixed (an unauthenticated users endpoint that exposes plain-text passwords), and it documents every smaller limitation that remains.

## 1. Introduction and Problem Statement

### 1.1 Context: the software under test

NoteGenius (`liu-chun-wu/NoteGenius`) is an existing note-taking web application: a Django 5.1.7 and Django REST Framework 3.16.0 backend, a React 19 frontend, and Gemini-based AI features. Users log in with a session, write notes with tags, nest notes under parent notes, and attach images. I pinned the upstream revision `d2161820` and copied its full history into `NoteGenius-refactored`, where all formal work happened through branches, Issues, and pull requests. The upstream project had **no automated tests**. Before the formal work, I added a locked test environment (Python 3.11, pytest 8.4, SQLite in memory) and three characterization tests of the note endpoints.

### 1.2 What I built

The project's own software is the **verification workflow** around the agent (Section 4.1): Claude Code (`claude-opus-5-5`, effort high) as the implementation agent; four ECC components adapted to pytest (`tdd-workflow` and `verification-loop` skills, `code-reviewer` and `pr-test-analyzer` agents); and about a dozen operator tools that record, freeze, check, evaluate, and publish each attempt (Section 2.6).

### 1.3 Motivation

Two problems motivated the work.

1. **NoteGenius needed tests.** With no tests, nobody had checked whether one user could reach another user's data. Operator probes on the code confirmed that they could (Section 2.2).
2. **Agent TDD claims are hard to check.** An agent can write the code first, write tests afterwards, and still report "RED, GREEN, REFACTOR". Its tests can pass while missing requirements. A reviewer who sees only the final diff cannot tell.

The research question was: **can a human verify an agent's TDD process and the adequacy of its tests from preserved evidence, and what does that evidence show for real defects in NoteGenius?**

## 2. Test Strategy Document

### 2.1 Testing scope

| In scope | Out of scope (and why) |
| --- | --- |
| Note API (`/api/notes/`): create, update (`PUT`, `PATCH`), retrieve, list, delete | Frontend (React): the slices change only server rules |
| Note parent rules (S1): owner, existence, self-parent, loops | Gemini AI endpoints: external service, planned as optional slice S4 and dropped for time |
| Note-image API (`/api/note-images/`, S2): every operation by owner, other user, logged-out caller | Login and the users endpoint: the defect needs a password-storage redesign (D51); reported, not fixed |
| Note `user` field (S3): own, other, missing, invalid ids on create and update | Direct file URLs under `/media/`: found in S2 review, recorded as a known limitation |
| Preserved behavior around each change (characterization tests) | Data stored before a change (for example existing cross-user links) |
| Fixed coverage scope: `models.py`, `serializers.py`, `views.py`, `permissions.py` | Performance, concurrency, and MySQL-specific collation |

### 2.2 Risk assessment

Product risks come from probes I ran on the original code before each slice; process risks come from the six pilot runs.

| ID | Failure mode | Severity | Evidence | Response |
| --- | --- | --- | --- | --- |
| P1 | Another logged-in user can list, read, replace, and delete a user's note images | Critical (confidentiality, data loss) | Probe on `3f40927`: 200 and 204 responses (D51) | Fixed in S2 |
| P2 | A note owner can give a note to another user with `PATCH {"user": other}`; the owner then gets 404 | Critical (integrity, data loss for the owner) | Probe on `65fc21c` (D53) | Fixed in S3 |
| P3 | A note can be placed under another user's note, under itself, or under its own descendant (a loop) | High (integrity; a loop breaks tree display) | Probe on `00e1c16` (D49) | Fixed in S1 |
| P4 | A logged-out caller can list every user with plain-text passwords, change any password, and delete any user | Critical (authentication) | Probe on `3f40927` (D51) | Reported; not fixed (out of scope) |
| P5 | Stored images are served under `/media/` without a login or ownership check | High (confidentiality) | S2 reviewer question, confirmed on a scratch copy | Known limitation S2-L1 |
| P6 | An image upload with a non-numeric `note` returns HTTP 500 | Medium (robustness) | S2 reviewer finding, confirmed on a scratch copy | Known limitation S2-L2 |
| A1 | The agent writes code before a failing test, or reports TDD it did not do | High | Pilot-01: only 1 of 7 tests had a valid RED | RED gate (D16, D22) and `tdd-check.py` on recorder snapshots |
| A2 | Agent tests pass but miss requirements | High | Pilots missed the empty-list and single-item boundaries | Hidden reference, requirement mapping, mutation testing |
| A3 | The agent reads the hidden reference | High | Ignored files are still readable | Read-deny rules, Bash sandbox, canary check (D11) |
| A4 | LLM reviewers copy reference gaps instead of finding their own | Medium | Pilot-03: both reviewers repeated the mapping's gap | Review packet excludes reference results; isolation check (D29, D45) |
| A5 | Evidence is edited or misordered after the run | Medium | S3 clock anomaly (Section 4.4) | SHA-256 of every log and snapshot; raw logs kept unedited |

### 2.3 Test design approach

Every test is an API-level integration test through DRF's test client, with a real database and real session authentication. Only external services would be substituted, and none were needed. Each test checks three oracles: **status code**, **response body**, and **persisted state**. For example, after a rejected request, "nothing changed" is checked by reading title, content, parent, owner, and tag links back from the database.

Two test suites exist for each slice:

- **Agent tests**: written by the agent from the public specification under the RED gate.
- **Hidden reference**: example tests I designed from the same specification before the agent started, in a separate context. The agent could not read them. Each reference was checked to fail on the starting revision in exactly the expected rows and to pass on a scratch sample fix.

### 2.4 Equivalence partitioning

The partitions below are the ones used in the hidden references. The agent's tests were mapped against them (Section 4.3).

**S1: the `parent` value on create, `PATCH`, and `PUT` (27 reference rows).**

| Class | Partition | Expected |
| --- | --- | --- |
| Valid | absent; `null` | 201/200, `parent` is `null` (or unchanged when absent on `PATCH`) |
| Valid | own note (top level, nested, sibling, ancestor, unrelated, current parent) | 201/200, parent stored |
| Invalid | another user's note | 400 with `parent` key, nothing changed |
| Invalid | missing `id` | 400, **indistinguishable** from another user's note |
| Invalid | the note itself | 400, note unchanged |
| Invalid | a descendant of the note | 400, note unchanged |

**S3: the `user` value on create, `PATCH`, and `PUT` (22 reference rows).**

| Class | Partition | Expected |
| --- | --- | --- |
| Valid | session user's own `id`; `PATCH` without `user` | 201/200, owner kept |
| Invalid | another user's `id`; a third user's `id` | 400 with `user` key, nothing created or changed |
| Invalid | missing `id` | 400, indistinguishable from another user's `id` |
| Invalid (preserved) | absent on create or `PUT`; `null`; not an integer | 400 |
| Invalid (preserved) | any `user` value on another user's note | 404 |

**Pairwise oracle for indistinguishability.** S1-R4, S2-R5, and S3-R3/R6 require that "another user's object" and "a missing object" produce identical responses, so that a caller cannot detect which ids exist. The tests send both requests and compare status, keys, and the body after masking the submitted id.

### 2.5 Decision table (S2) and boundary value analysis

**S2 decision table: caller × operation on `/api/note-images/` (28 reference rows).**

| Caller \ Operation | List | Retrieve | Upload | `PUT` / `PATCH` | Delete |
| --- | --- | --- | --- | --- | --- |
| Logged out | 403 | 403 | 403 | 403 | 403 |
| Owner | 200, only own images | 200 | 201 (own note) | 200, change stored | 204, removed |
| Another user | 200, only own images | **404** (was 200) | 404 (was already correct) | **404** (was 200) | **404** (was 204) |
| Missing `id` | — | 404, same body as another user | 404 (missing note) | 404, same body | 404, same body |

Bold cells were the defect: the reference rows for them failed on the starting revision (11 of 28).

**Boundaries probed.**

| Slice | Boundary | Values |
| --- | --- | --- |
| S1 | Loop length (ancestor chain from the requested parent back to the note) | 1 (self), 2 (child), 3 (grandchild), 4 (great-grandchild); plus non-loops just outside: sibling, grandparent, current parent |
| S1, S3 | Missing `id` | an `id` larger than every existing `id` |
| S2 | Number of images in the caller's list | 0 (empty list while others have images), 1, 3 across two notes |
| S3 | Number of other users | 1 (another user) and 2 (a third user) |
| Pilots | `tag_names` duplicates | exact duplicate, duplicate after whitespace trimming, case variants (`Work`/`work`), empty list, single item |

### 2.6 Automation and tools

| Tool | Configuration and role |
| --- | --- |
| pytest 8.4.2, pytest-django 4.14, DRF `APIClient` | `Test.settings_test`, SQLite in memory; locked in `requirements-test.lock.txt` |
| coverage.py 7.17 | Statement and branch coverage over the fixed four-file scope; agent-only and full-suite runs; **diff coverage** of each attempt's changed lines (D41) |
| mutmut 3.8.1 | In CI, mutates the changed module and runs only that slice's agent tests; `mutation-split.py` separates mutants in changed functions from the rest of the module (D37); survivors triaged by hand |
| Hypothesis (property-based fuzzing) | Fixed seed, 50–100 examples; three properties verified in pilots 05 and 06 (3 of 3 passed on the fix, 3 of 3 failed on the original code). Formal slices used example tests only, because their inputs are ids and ownership states rather than value ranges |
| GitHub Actions (`slice-ci.yml`) | On each PR: tests with coverage, mutation testing, both LLM reviews posted as PR comments; on `main`: tests and coverage. Only failing tests fail CI (D31) |
| `record_command.py` | Runs each RED/GREEN command and stores `output.log`, the argv, the exit code, timestamps, and SHA-256 snapshots of every source file before and after |
| `tdd-check.py` | Verifies the RED gate from the snapshots, independently of the agent's own log: each behavior test has a failing RED recorded while the implementation still equalled the start commit |
| `evaluate-attempt.sh` | Runs the hidden reference on the frozen candidate and on the starting revision, outside the agent workspace; only counts leave the private area |
| `run-pipeline.py`, `publish-attempt.py`, `check-review-isolation.py` | Freeze, evaluate, push, open the PR, post a summary comment, download CI results, check that each reviewer read only its packet |
| Workflow dashboard | Shows each attempt's stage live or as a replay (monitoring only) |

### 2.7 Measurement and acceptance rules

These rules were fixed before the first formal run.

- **RED Observation Rate:** valid behavioral REDs ÷ behavior-development tests. Import errors or setup failures do not count as RED.
- **Requirement coverage:** a reference row counts only when an agent test exercises the same behavior and asserts its outcome. Acceptance target: 100% of mandatory rows.
- **Mutation score:** killed ÷ (generated in changed functions − equivalent), with each equivalent mutant justified in a triage file.
- **Coverage:** reported without a threshold (D10). Most of `views.py` (login, Gemini, images) lies outside the slices.
- **Decision:** the student accepts, rejects, or requests a new attempt, after reading both reviews and recording a disposition for every finding.

## 3. Workflow

```mermaid
flowchart TD
    H1{"Student approves<br/>specification, prompt, launch"}
    H2["Hidden reference<br/>(operator area, unreadable to agent)"]
    A1["Agent writes tests<br/>for every requirement"]
    A2["RED gate: record a failing run<br/>for each test (record_command.py)"]
    A3{"Failed for the<br/>right reason?"}
    A4["Characterization<br/>(no code change)"]
    A5["Minimal implementation,<br/>GREEN, regression, local commit"]
    F1["Freeze candidate;<br/>tdd-check.py verifies RED gate"]
    V1["Hidden-reference evaluation,<br/>coverage, diff coverage (local)"]
    P1["Push, open PR,<br/>post summary comment"]
    C1["CI: tests, coverage, mutation,<br/>code-reviewer, pr-test-analyzer"]
    H3{"Student: dispositions<br/>and decision"}
    M1["Student merges PR into main"]

    H1 --> A1
    A1 --> A2
    A2 --> A3
    A3 -->|"Already passes"| A4
    A3 -->|"Valid RED"| A5
    A4 --> F1
    A5 --> F1
    H2 --> V1
    F1 --> V1
    V1 --> P1
    P1 --> C1
    C1 --> H3
    H3 -->|"Accept"| M1
    H3 -->|"New attempt"| H1
```

Human gates come only before the launch and after CI. Between them, the pipeline runs without intervention and stops only on a failure (D25, D45). The agent commits locally and has no GitHub access. The pipeline pushes, and only the student merges (D30).

## 4. Core Technical Work: the TDD Journey

### 4.1 From pilots to formal slices

Six pilots debugged the workflow before any formal slice. Their results stay outside the formal metrics.

| Run | Purpose | Key result |
| --- | --- | --- |
| Pilot-01 | First run, ECC TDD skill revision 1 | Correct fix, but only 1 of 7 tests had a valid RED: the agent fixed the bug after the first test, so later tests passed immediately |
| Pilot-02 | Same specification, revision 2 with the **RED gate** (no code change without an observed failing test) | 6 of 6 behavior tests failed first (`assert 500 == 400`); 4 characterization tests |
| Pilot-03 | Different specification (duplicate tag names on `/api/tags/`), dashboard test | 12 of 12 reference tests; reviewers repeated the reference gap, which led to packet isolation (D29) |
| Pilot-04 | Formal workflow end to end on GitHub (PR, CI, LLM reviews in CI) | Same results as pilot-03; two pipeline bugs found and fixed |
| Pilot-05 | Hypothesis properties and diff coverage | Properties 3 of 3; diff coverage 8 of 8 statements |
| Pilot-06 | Final workflow order (evaluate before push, PR summary comment) | All 7 acceptance criteria passed |

The pilot-01 to pilot-02 comparison is the clearest finding about agent TDD. Without the gate, a correct first fix also satisfied untested requirements, so three new-behavior tests never failed. With the gate, every new-behavior test failed first. This led to the **batched RED gate** used in every formal slice (D22): the agent writes tests for all requirements, records a RED for each, and only then changes code.

### 4.2 Tests written vs. code written

**Figure 1** follows `main` of `NoteGenius-refactored` merge by merge. The bars show cumulative test lines (agent and characterization tests); the line shows cumulative production lines added in `backend/app01`.

```mermaid
xychart-beta
    title "Tests written vs. code written on main (cumulative lines)"
    x-axis ["Upstream", "Setup", "S1", "S2", "S3", "Refactor"]
    y-axis "Lines" 0 --> 1600
    bar [0, 77, 605, 1091, 1552, 1552]
    line [0, 1, 25, 31, 35, 42]
```

| Milestone (commit) | Date | Tests (cases) | Test lines | Production lines added (cumulative) |
| --- | --- | --- | --- | --- |
| Upstream (`d216182`) | 2025-06-25 | 0 | 0 | 0 |
| Setup (`00e1c16`) | 2026-11-30 | 3 | 77 | 1 |
| S1 merged (`3f40927`) | 2026-12-26 | 28 | 605 | 25 |
| S2 merged (`65fc21c`) | 2026-12-26 | 55 | 1,091 | 31 |
| S3 merged (`3905a29`) | 2026-12-28 | 91 | 1,552 | 35 |
| Refactor merged (`d7cca54`, PR #17) | 2026-12-28 | 91 | 1,552 | 42 (and 20 removed) |

The ratio is about 44 test lines per production line ($1552 / 35 \approx 44$). The defects were small rule omissions, and finding, pinning, and proving them took far more test code than fixing them.

**Figure 2** zooms into the three agent sessions. Each bar is a phase, timed from the transcript and the recorder (minutes:seconds after launch).

```mermaid
gantt
    title Agent sessions, minutes and seconds after launch
    dateFormat mm:ss
    axisFormat %M:%S
    section S1
    Read spec, write 25 tests (528 lines)   :s1a, 00:00, 01:12
    RED gate, 25 recorded runs              :crit, s1b, 01:31, 02:05
    Implement (24 lines)                    :milestone, s1c, 03:03, 0s
    GREEN and regression                    :s1d, 03:08, 03:21
    Verify and report                       :s1e, 03:21, 05:14
    section S2
    Read spec, write 22 tests (486 lines)   :s2a, 00:00, 01:30
    RED gate, 22 recorded runs              :crit, s2b, 01:41, 02:13
    Implement (6 lines)                     :milestone, s2c, 02:57, 0s
    GREEN and regression                    :s2d, 02:59, 03:11
    Verify and report                       :s2e, 03:11, 05:31
    section S3
    Read spec, write 20 tests (461 lines)   :s3a, 00:00, 01:16
    RED gate, 20 recorded runs              :crit, s3b, 01:27, 01:53
    Implement (4 lines)                     :milestone, s3c, 02:36, 0s
    GREEN and regression                    :s3d, 02:41, 02:50
    Verify and report                       :s3e, 02:50, 04:33
```

In every session, all test code exists and every RED is recorded before the first production edit. The gap between the last RED and the edit (43 to 58 seconds) is the agent classifying results and planning the fix. The recorder's file snapshots confirm the order independently of the agent's log: every RED snapshot holds the starting implementation.

### 4.3 Results of the formal slices

| Measure | S1: parent validation | S2: image access | S3: note owner |
| --- | --- | --- | --- |
| Issue / PR | #11 / #12 | #13 / #14 | #15 / #16 |
| Agent session | 5 min 14 s, 85 turns, $1.91 | 5 min 31 s, 78 turns, $2.07 | 4 min 33 s, 82 turns, $1.60 |
| Implementation | `validate_parent` and a `parent` queryset limit in `serializers.py` | `NoteImageViewSet.get_queryset` in `views.py` | one `user` queryset limit in `serializers.py` |
| Agent tests (functions / cases) | 25 / 25 | 22 / 27 | 20 / 36 |
| Valid RED / behavior tests | 10 / 10 | 10 / 10 | 7 / 7 |
| Characterization tests | 15 | 12 | 13 |
| Agent tests on the original code | 10 fail, 15 pass | 10 fail, 17 pass | 8 fail, 28 pass |
| Hidden reference on candidate | 27 / 27 | 28 / 28 | 22 / 22 |
| Hidden reference on original code | 13 fail (all expected) | 11 fail (all expected) | 9 fail (all expected) |
| Mandatory rows matched by an agent test | 18 / 19 | 19 / 19 | 13 / 13 |
| All rows matched | 25 / 27 | 27 / 28 | 20 / 22 |
| Diff coverage (agent tests only) | 16/16 statements, 6/6 branches | 3/3 statements | 1/1 statement |
| Mutation, changed functions (after triage) | 24 / 25 (5 equivalent) | 5 / 5 | 19 / 19 (1 equivalent) |
| CI | passed | passed | passed |
| LLM review findings (code-reviewer + pr-test-analyzer) | 2 + 8 | 3 + 10 | 3 + 8 |
| Human additional findings | 1 | 1 | 2 |
| Decision | accepted, 4 known limitations | accepted, 2 known limitations | accepted, 2 known limitations |

Totals: RED Observation Rate $27/27 = 100\%$; hidden reference $77/77$; mandatory rows $50/51 = 98\%$; mutation $48/49 = 98\%$ in changed functions. The full suite on `main` after S3 covers 183 of 268 statements (68%) and 21 of 54 branches in the fixed scope. The uncovered code is mostly login, user, Gemini, and tag code outside the slices.

**The one missed mandatory row** (S1, REF-21: move a note under its grandparent) and the one real surviving mutant (S1, mutant #13: the guard against loops stored before the rule existed) are both S1 known limitations. The candidate passes REF-21, so the gap is in the agent's tests rather than in the code. Mutation testing and the hidden reference found the same weakness from two directions.

### 4.4 What the evidence caught

Two episodes show the verification layer working.

1. **A false reviewer claim (pilot-01).** A reviewer reported that a test had been edited after its RED. The recorder snapshots showed the test file's hash unchanged between RED and GREEN, so the claim was rejected with evidence.
2. **An impossible timestamp (S3).** Both CI reviewers noticed that record `R5-01-red` finished 81 ms before it started and asked whether it had been altered. The log's SHA-256 matched its record. The file modification times, the transcript's out-of-order line stamps, and the kernel log ("Time jumped backwards", Hyper-V time sync) showed that the WSL2 host clock stepped back about one second during the run. The record was accepted, and the gap in `tdd-check.py` (it does not check that a run finishes after it starts) was recorded as limitation S3-L2.

### 4.5 Defects found, fixed, and remaining

| Defect | Status |
| --- | --- |
| Cross-user parent links, self-parent, and loops of any length (P3) | Fixed in S1 (PR #12) |
| Cross-user image list, retrieve, replace, delete (P1) | Fixed in S2 (PR #14) |
| Note moved to another user through `user` (P2); create naming another user silently ignored | Fixed in S3 (PR #16) |
| Users endpoint exposes plain-text passwords to logged-out callers (P4) | **Open**, reported |
| `/media/` image files reachable without login (P5, S2-L1) | Open, known limitation |
| HTTP 500 on upload with a non-numeric `note` (P6, S2-L2) | Open, pre-existing |
| Loop check not safe under simultaneous updates (S1-L4) | Open, outside the specification |
| Logged-out create returns a field error instead of "使用者未登入" (S3-L1) | Accepted; the dead check was removed in the refactoring below |

### 4.6 Refactoring example: redundant ownership checks in `NoteViewSet`

After S3, `NoteViewSet` in `backend/app01/views.py` still carried three hand-written ownership checks from the original code.

```python
def perform_create(self, serializer):
    user_id = self.request.session.get('user_id')
    if not user_id:
        raise ValidationError("使用者未登入")
    user = get_object_or_404(User, id=user_id)
    serializer.save(user=user)

def perform_update(self, serializer):
    user_id = self.request.session.get('user_id')
    if serializer.instance.user_id != user_id:
        raise ValidationError("無權限修改此筆記")
    serializer.save()

def perform_destroy(self, instance):
    user_id = self.request.session.get('user_id')
    if instance.user_id != user_id:
        raise ValidationError("無權限刪除此筆記")
    instance.delete()
```

The slices had moved each rule to an earlier point in the request. `get_queryset` returns only the session user's notes, so another user's note gives 404 before `perform_update` or `perform_destroy` runs. Since S3, the serializer accepts only the session user as `user`, so a create without a session fails validation before `perform_create` runs. Three pieces of evidence showed the checks were dead code: coverage marked lines 143, 151, and 157 as never executed; the S2 mutation triage had classed the `perform_destroy` mutants as unreachable; and the S3 reviewers flagged line 143 as unreachable.

**Refactoring.** I deleted the three methods, so the default `ModelViewSet` methods take over, and added a comment that names where ownership is enforced: 7 insertions and 20 deletions (commit `dde95b2`, PR #17, merged as `d7cca54`).

**Safety net.** I ran the 91 tests on `main` plus the 77 released hidden-reference tests from S1–S3 before and after the change, and CI ran the suite again on the PR.

| Check | Before | After |
| --- | --- | --- |
| 91 tests + 77 reference tests | 168 passed | 168 passed |
| Unexecuted lines in `NoteViewSet` | 143, 151, 157 | none |
| Partial branches in `views.py` | 3 | 0 |
| `views.py` statements | 151 | 135 |
| CI on the PR (run 52280173820) and on `main` (run 52282121308) | — | passed |

**Control.** To check that the suite would catch a wrong refactoring, I also removed `get_queryset` on a scratch copy. That variant failed 16 tests: 12 S3 agent tests, 2 characterization tests, and 2 S3 reference tests. The suite therefore protects the ownership rule that the refactoring depends on. Without these tests, deleting authorization code would have been a gamble; with them, it took one run before and one after. Records: `artifacts/refactor-01/`.

The agent itself never refactored. In all nine runs it reported "refactor skipped" because each change was a few lines with no duplication. The duplication only became visible across slices, which is a level that no single-slice agent session sees.

## 5. AI Process Statement

### 5.1 Tools used

| Tool | Role |
| --- | --- |
| Claude Code 2.1 with `claude-opus-5-5` (effort high), headless (`claude -p`) | Implementation agent in an isolated workspace; tools limited to `Bash`, `Read`, `Edit`, `Write`, `Skill`; read-deny rules and a Bash sandbox; no GitHub token; a $30 budget cap and a 90-minute limit |
| The same model in GitHub Actions | `code-reviewer` and `pr-test-analyzer` reviews, each in a fresh session that reads only a review packet |
| ECC (affaan-m/ECC, revision `3f14a103`) | Source of the four adapted components; installed per project, no hooks |
| Claude Code (Opus 5.5) as operator assistant | Drafted specifications, hidden references (in a context separate from the implementation agent), prompts, operator tools, evidence records, the refactoring in Section 4.6, and drafts of this report |

The student decided every specification, scope choice, reference validation, launch, disposition, and merge. Each decision is logged with its date in `operator/decisions.md` (D01–D55).

### 5.2 Prompts that worked well

**Prompt 1: the implementation prompt (excerpt, S3).** It worked because it states the RED gate as an ordered procedure with a stop rule. In pilot-01, the vaguer "follow TDD" wording let the fix come before most tests.

```text
1. Before changing any implementation file, write tests for every
   requirement and stated definition in the specification.
2. Record a RED run for each test with record_command.py, still before
   any implementation change, and classify it.
3. No implementation change without an observed valid RED. A test that
   passes at the RED gate stops that requirement's cycle: if the behavior
   already exists, log the test as characterization; if the test is
   inadequate, revise it and record a new RED.
4. Only after every requirement is classified, implement the minimum
   change for the requirements with a valid RED.
```

**Prompt 2: the reviewer prompt (fixed for all runs).** It worked because it forces reviewers to separate what they confirmed from what they guessed, and to cite evidence.

```text
Check specification compliance; test inputs and oracles; weak assertions;
over-mocking; boundaries; authorization; regression risks; surviving mutants;
and completeness of RED/GREEN evidence. Distinguish confirmed findings from
questions and missing evidence. Cite file locations and artifact records.
```

### 5.3 How AI output was verified

- **Process claims.** I never took the agent's TDD log at face value. `tdd-check.py` rebuilt every RED and GREEN from the recorder's SHA-256 snapshots. A RED counts only if the implementation files equalled the start commit at that moment and the failure was an assertion about the specified behavior. Pilot-01 showed why: the agent's log looked like TDD, but the snapshots showed the fix after the first test.
- **Test adequacy.** Hidden references, unreadable to the agent and verified by a canary file, checked the agent's results. Each reference was itself validated: it had to fail on the original code in exactly the predicted rows and pass on a sample fix.
- **Fault detection.** Mutation testing measured whether the agent's tests kill faults in the changed code. Every equivalent mutant has a written justification.
- **Reviewer output.** I treated every LLM finding as a claim to check. All 34 S1–S3 findings got a recorded disposition. Several were confirmed by hand on scratch copies (for example the `/media/` exposure and the HTTP 500). Others were explained with evidence (the S3 clock step).
- **Operator assistant output.** I checked its references on the original code and on a sample fix, its probes by rerunning them, and its refactoring with the 168-test safety net and a control run.

## 6. Conclusion and Reflections

**Answer to the research question.** Yes, with the right evidence. A human could verify the agent's TDD process for every behavior test (27 of 27 valid REDs, confirmed from file snapshots rather than the agent's log), and could measure the adequacy of its tests against an independent reference (50 of 51 mandatory rows) and mutation testing (48 of 49). With the RED gate, the agent followed test-first order reliably and fixed three real defects for under $6 in agent cost. It still left gaps that only independent checks revealed: a missing grandparent move, an untested stored-loop guard, and boundaries missed in the pilots.

**Hardest part.** Designing evidence that cannot be faked or misread was harder than getting the agent to write good code. Every new check exposed a new way to be wrong: an agent that tests after fixing (pilot-01), reviewers that copy reference gaps (pilot-03), a mutation run that silently tested the unmutated code, and a host clock that ran backwards (S3). Each needed a tool change and a recorded decision.

**With two more weeks I would:**

1. Fix the users endpoint (hashed passwords, authenticated access) and protect `/media/` files, as a new slice under the same workflow.
2. Make `tdd-check.py` reject records that finish before they start, and record a monotonic clock next to wall-clock time.
3. Run each slice several times to measure variance, and compare batched RED with one-test-at-a-time cycles.
4. Add property-based tests to formal references, for example random note trees for the S1 loop rule.
5. Add the dropped AI-boundary slice: Gemini failures and invalid responses through a deterministic substitute.

## Appendix A. Evidence index

| Evidence | Location (project repository) |
| --- | --- |
| Decisions D01–D55 | `operator/decisions.md` |
| Specifications | `operator/specifications/slice-0{1,2,3}.md` |
| Hidden references (released) | `operator/released-references/slice-0{1,2,3}/` |
| Prompts and command sheets | `operator/prompts/`, `operator/agent-input/` |
| Per-attempt evidence: manifest, transcript, recorder runs, TDD check, evaluation, mutation triage, CI results, reviews, human review | `artifacts/slice-0{1,2,3}/attempt-01/` |
| Pilots | `artifacts/pilot/pilot-0{1..6}/` |
| Refactoring | `artifacts/refactor-01/` |
| Baseline and environment | `artifacts/baseline/` |
| Issues, PRs, CI runs, review comments | `liu-chun-wu/NoteGenius-refactored`: Issues #11, #13, #15; PRs #12, #14, #16, #17 |
