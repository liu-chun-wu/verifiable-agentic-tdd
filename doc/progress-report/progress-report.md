# Progress Report: Evaluating ECC Support for Specification-Driven TDD in NoteGenius

Report date: November 20, 2026 (draft)  
Repository: <https://github.com/liu-chun-wu/software_testing_final_project> (local; nothing pushed yet)  
System under test: [NoteGenius](https://github.com/liu-chun-wu/NoteGenius) at `d2161820e2a94536170f6bf95bb8c09848b93192`, plus local test-infrastructure baseline commit `e58e5f0`  
ECC: [affaan-m/ECC](https://github.com/affaan-m/ECC) at `3f14a103a8694e51c1df9a806217a6d0b5f7a6f7` (VERSION 2.2.3)

## 1. Objectives

1. Identify which ECC components can be reused in Claude Code for this project.
2. Establish what guidance or automation each component provides in practice.
3. Test whether the configured workflow produces a traceable RED–GREEN–REFACTOR cycle.
4. Identify the checks NoteGenius needs to assess correctness and test quality.

The two pilots are feasibility runs on one small specification. Their observations describe these runs and are excluded from the formal results.

## 2. Work status

| Work item | Status | Evidence |
| --- | --- | --- |
| Pin and archive NoteGenius and ECC sources | Completed | `artifacts/baseline/source-record.md` |
| Reproducible test environment; local baseline commit of test infrastructure | Completed | `requirements-test.lock.txt`, `artifacts/baseline/`, commit `e58e5f0` |
| Baseline: upstream suite has 0 tests; 3 operator characterization tests pass | Completed | `artifacts/baseline/README.md` |
| Adapt and install 4 ECC components as project-scoped Claude Code skills and agents | Completed; TDD skill at revision 2 | `doc/ecc-component-analysis.md`, `ecc-adapted/` |
| Isolation: read-deny rules, Bash sandbox, excluded personal configuration | Completed and verified | `artifacts/pilot/canary/` |
| Pilot-01 (TDD skill revision 1) | Completed | `artifacts/pilot/pilot-01/` |
| Pilot-02 (TDD skill revision 2, same specification) | Completed | `artifacts/pilot/pilot-02/` |
| Evaluation against an independent hidden reference; wrong-fix mutant check | Completed for both pilots | `evaluation/` in each pilot folder |
| Mutation analysis (mutmut 3.8.1, `serializers.py`, agent tests only) | Pilot smoke run completed for both pilots; formal analysis planned for the core slices | `evaluation/07-mutation/` in each pilot folder |
| ECC review agents on frozen packets | Completed for both pilots | `review-*.md` in each pilot folder |
| Human dispositions of review findings | Deferred until the process is stable (D17) | `pilot-01/human-review.md` (proposal) |
| Progress slides (provisional 8-minute version) | Draft completed | claude.ai Slides artifact `MaWCq964McpptnDfAgzrPV` |
| Demo run sheet | Completed | `doc/progress-report/progress-demo-runsheet.md` |
| Backup | PDF export of the deck planned; live replay and its recording dropped by the student on 2026-11-21 | `doc/progress-report/progress-demo-runsheet.md` |
| Formal slices S1–S3, mutation analysis, CI | Planned | `doc/project-execution-plan.md` |
| Course logistics (report date, format) | Blocked on instructor information | `operator/decisions.md` D03, D04 |

## 3. ECC components

| Component | Function in this project | Status |
| --- | --- | --- |
| `tdd-workflow` skill | Test-first guidance adapted to pytest and the command recorder; revision 2 adds a RED gate | Executed in both pilots |
| `verification-loop` skill | Check, tests with coverage, secret scan, diff review | Executed in both pilots |
| `code-reviewer` agent | Independent code review of a frozen packet | Executed in both pilots |
| `pr-test-analyzer` agent | Test-quality and TDD-evidence review | Executed in both pilots |
| `tdd-guide` agent | Subagent-based TDD guidance | Source-inspected; excluded (delegation prohibited) |

ECC ships 327 skills, 72 agents, 98 commands, and hook sets including memory persistence. The project installs only the four adapted files, per project, with no hooks. Adaptations replaced JavaScript tooling and the fixed 80% coverage gate with pytest commands, recorded evidence, and human-set thresholds.

## 4. Pilots

**Specification (approved by the student):** note create and update requests with repeated `tag_names` must return HTTP 400 with a `tag_names` error and change nothing; distinct names keep working. Before the change, duplicates caused HTTP 500 (`IntegrityError`).

**Authorship.** The operator assistant wrote both prompts, both command sheets, and the ECC adaptations. The student approved the specification, model, and effort for pilot-01, and approved the pilot-02 prompt, command sheet, and skill revision before launch (D15, D18). For formal slices the student writes the implementation prompt.

**What changed between the pilots.** Only the TDD skill (revision 2), the command sheet, and the prompt. Revision 2 implements the student's rule (D16): no implementation change without an observed failing test, and a test that passes before implementation stops its cycle. The specification, settings, verification skill, recorder, model, and effort were byte-identical.

### Results

| Observation | Pilot-01 (revision 1) | Pilot-02 (revision 2) |
| --- | --- | --- |
| Run | 59 turns, 4 min 48 s, $1.30 | 59 turns, 5 min 35 s, $1.37 |
| Implementation | 5-line `validate_tag_names` | Same validator, 7 lines with a comment |
| Tests written | 7 | 10 |
| Valid behavioral RED before implementation | 1 of 7 tests; 1 of 3 requirements | **6 of 6 behavior tests; 2 of 2 new-behavior requirements** |
| Tests passing before implementation | 6, all written after the fix (3 of them test new behavior) | 4, all for P1-R3 (existing behavior), correctly stopped as characterization |
| Tests with no observed RED that test new behavior | 3 | **0** |
| RED failure form | Unhandled exception before any assertion | Assertion failure `500 == 400` |
| Test file changed after RED | No | No |
| Suite result | 10 passed | 13 passed |
| Hidden reference on candidate / baseline | 10 of 10 / 5 failed | 10 of 10 / 5 failed |
| Agent tests on baseline (fault detection) | 4 failed, 3 passed | 6 failed, 4 passed |
| Wrong-fix mutant (400 after a partial write) | 4 of 4 duplicate tests kill it at state assertions | 6 of 6 behavior tests kill it at state assertions |
| Mutation analysis (mutmut, `serializers.py`) | 47 generated, 40 killed, 6 equivalent, 1 real survivor: 40 of 41 | Identical: 40 of 41 |
| Requirement representation (mandatory / all reference cases) | 4 of 4 / 8 of 10 | 4 of 4 / 8 of 10 (both miss empty list and single item) |
| Agent-only coverage, fixed scope | Statements 156 of 252, branches 12 of 50 | Statements 156 of 252, branches 12 of 50 |
| code-reviewer | 2 findings (1 MEDIUM, 1 LOW), APPROVE | 4 LOW, APPROVE |
| pr-test-analyzer | 9 findings; main: missing RED for P1-R2 | 11 findings; main: batched cycles, state oracles not observed failing |

The pilot-02 RED gate was verified from the recorder snapshots, independent of the agent's log: all 10 RED records saw the baseline `serializers.py`, the last RED ran 35 seconds before the first modified snapshot, and `serializers.py` was the only implementation file changed.

### Findings

1. **The stricter rule produced complete test-first evidence.** With revision 1, a correct first fix also satisfied untested requirements, leaving 3 new-behavior tests without an observed RED. With revision 2, every new-behavior test failed first, and the existing-behavior tests were classified as characterization instead of driving code.
2. **Batched RED trades per-test increments for completeness.** In pilot-02 one change turned all six behavior tests green, so the cycles did not drive the code separately (pr-test-analyzer F2). Whether batched RED satisfies the formal protocol is an open decision.
3. **State oracles work, though TDD never showed them failing.** Every RED stopped at the status check. A wrong-fix mutant that returns 400 after a partial write was killed in both pilots at the persisted-state assertions, which answers both reviewers' concern with evidence.
4. **The agents reported accurately and the reviewers found no product defects.** One reviewer claim in pilot-01 (test edited after RED) was disproved by recorder snapshots; advisory findings need human verification against raw evidence.
5. **The baseline commit fixed the diff problem.** Pilot-02's candidate diff contains only the agent's change.
6. **Mutation analysis rates both suites equally.** Both pilots kill 40 of 41 non-equivalent mutants; the one real survivor is a PATCH without `tag_names`, which no test sends (pre-existing behavior outside the specification). The RED gate improved evidence of test-first order; fault-detection strength was already the same. The first mutmut run was invalid because pytest-django imported the unmutated code when `manage.py` was not copied; it is preserved and the tool is fixed.
7. **Running Claude Code safely needed adjustments**, found in verification runs before pilot-01: project allow rules are ignored until a workspace is trusted, account-level tools load unless `--tools` restricts them, and `acceptEdits` approved `rm` without an allow rule.

### Workflow used in pilot-02

Green: ECC components. Blue: project verification components. Orange: human decisions. Gray: Claude Code isolation controls.

```mermaid
flowchart TD
    H1{"Student approves<br/>specification and prompt"}
    H2["Hidden reference<br/>(operator area only)"]
    I1["Isolation controls<br/>read-deny rules, sandbox, limited tools"]
    E1["ECC skill: tdd-workflow<br/>(revision 2)"]
    T1["Write tests for every requirement"]
    R1["Record RED for every test<br/>(record_command.py)"]
    G1{"Test failed for<br/>the right reason?"}
    C1["Characterization<br/>(no implementation)"]
    T2["Minimal implementation"]
    R2["Record GREEN and regression"]
    E2["ECC skill: verification-loop"]
    F1["Freeze attempt<br/>(hashes, snapshots, candidate)"]
    V1["Evaluation<br/>reference, baseline, coverage, mutant"]
    E3["ECC agent: code-reviewer"]
    E4["ECC agent: pr-test-analyzer"]
    H3{"Student decides<br/>accept or new attempt"}

    H1 --> I1
    H2 --> V1
    I1 --> E1
    E1 --> T1
    T1 --> R1
    R1 --> G1
    G1 -->|"Already passing"| C1
    G1 -->|"Valid RED"| T2
    T2 --> R2
    C1 --> E2
    R2 --> E2
    E2 --> F1
    F1 --> V1
    F1 --> E3
    F1 --> E4
    V1 --> H3
    E3 --> H3
    E4 --> H3
    H3 -->|"Authorize new attempt"| H1

    classDef ecc fill:#d6f5d6,stroke:#2e7d32,stroke-width:2px,color:#000
    classDef verify fill:#dbe9ff,stroke:#1f5fbf,color:#000
    classDef human fill:#ffe5c2,stroke:#c26a00,stroke-width:2px,color:#000
    classDef iso fill:#eeeeee,stroke:#555555,color:#000
    class E1,E2,E3,E4 ecc
    class R1,R2,C1,F1,V1,H2 verify
    class H1,H3 human
    class I1 iso
```

## 5. Decisions and communications

Decisions are in `operator/decisions.md`. November 19: Claude Code with project-scoped ECC (no global install); `claude-opus-5-5` at effort high for implementation and review; pilot specification; sandbox setup. November 20: prompt authorship (D15), the stricter TDD rule (D16), deferral of review dispositions (D17), approval of pilot-02 inputs and the local baseline commit without push (D18). Course logistics remain open (D01–D04).

## 6. Unresolved problems

- The progress-report date, slot length, and format are unknown.
- Whether batched RED is acceptable for formal slices, or whether each implementation step must be driven by one failing test.
- Both pilots missed the empty-list and single-item boundaries of the reference.
- SQLite only; case-insensitive MySQL collation could reintroduce the crash (out of scope).
- Reviewers flagged a pre-existing ownership risk (writable `user` field), already a candidate for S2.

## 7. Next steps

| Target date | Step |
| --- | --- |
| November 21 | Decided: batched RED (test list first, then the RED gate) for formal slices (D22); plan, design, and guide amended |
| November 24 | Freeze coverage thresholds (D10) and the S1 specification and reference; the student writes the S1 prompt; candidate S1: tag-name length; S2: ownership reassignment via the writable `user` field |
| November 25 – December 1 | Execute S1; record instructor feedback from the progress report |
| December 2–8 | Execute S2; scope checkpoint on December 8 |
| December 22 | Final package |

## 8. Demo readiness

Checklist from the progress-report plan, section 8.

| Item | Status | Evidence |
| --- | --- | --- |
| Each claimed capability has a source reference or observed execution record | Done | `doc/ecc-component-analysis.md` status column |
| The demo uses the recorded environment and code revision | Done | Replay extracts the frozen candidate and uses the locked environment |
| RED output demonstrates the intended behavioral failure | Done | Pilot-02 RED: `assert 500 == 400` for all six behavior tests |
| GREEN and regression outputs are preserved | Done | `agent-records/` in both pilots |
| Requirement counts have explicit denominators and checked oracles | Done | `test-requirement-map.json`; wrong-fix mutant check |
| Source inspection, planned behavior, and observed results are distinguishable | Done | Status levels in the component analysis; manifests separate agent claims from operator checks |
| A short local rerun works without AI-service access | Done; not shown in class (dropped on 2026-11-21) | `operator/demo-replay.sh artifacts/pilot/pilot-02 app01/tests/agent/pilot_02` (about 2 seconds) |
| Recording, screenshots, and logs are available if live execution fails | Logs done; PDF export pending; no live execution in class | Transcripts and command records in both pilots; fallbacks in `doc/progress-report/progress-demo-runsheet.md` |
| The presentation fits the confirmed time slot | Pending | Slot length unknown (D03) |
| Remaining work connects to the final report and the December 22 target | Done | Section 7 |
