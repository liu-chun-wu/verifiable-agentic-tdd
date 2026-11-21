# Software Testing Final Project: Specification-Driven Agentic TDD for NoteGenius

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
    S2["2 · Agentic TDD<br/>ECC skill: tdd-workflow<br/>RED, GREEN, refactor"]
    S3["3 · Verify<br/>ECC skill: verification-loop"]
    S4["4 · Evaluate<br/>Project checks: hidden reference, mutation, coverage"]
    S5["5 · Review<br/>ECC agents: code-reviewer, pr-test-analyzer"]
    S6{"6 · Decide<br/>Human"}
    M1["GitHub PR and CI<br/>Human merge"]

    S1 --> S2
    S2 --> S3
    S3 --> S4
    S4 --> S5
    S5 --> S6
    S6 -->|"Accept"| M1
    S6 -->|"New attempt"| S2

    classDef human fill:#F3EADF,stroke:#B35F00,color:#14213D
    classDef ecc fill:#E3F1E4,stroke:#2E7D32,color:#14213D
    classDef project fill:#E7EEFA,stroke:#1F5FBF,color:#14213D
    class S1,S6,M1 human
    class S2,S3,S5 ecc
    class S4 project
```

| Role | Responsibility |
| --- | --- |
| Human (student) | Writes specifications and hidden references, approves prompts, decides every iteration, merges |
| Implementation agent | Writes tests and code under the TDD skill; every test run is recorded with source snapshots |
| ECC review agents | Advisory review of a frozen packet; they cannot trigger new work |
| Project-specific checks | Hidden-reference tests, requirement mapping, coverage, mutation analysis, RED-order verification from snapshots |

**Key rule (decision D16):** no implementation change without an observed failing test. A test that passes before implementation stops its cycle: the behavior already exists, or the test needs revision.

## What is expected

Deliverables by December 22, 2026 (course deadline December 29):

| Expected result | Evidence |
| --- | --- |
| Three evaluated slices across two subsystems | Specification, frozen hidden reference, tests, implementation, review record per slice |
| Every mandatory requirement has a traceable test with a checked oracle | Requirement-to-test maps with explicit denominators |
| Relevant regressions pass | Recorded regression runs |
| Statement and branch coverage for the selected modules | Coverage reports with a fixed module scope |
| At least one slice with a completed mutation analysis and survivor triage | mutmut results and triage records |
| TDD claims backed by raw evidence | Recorder output and source snapshots for every RED and GREEN |
| GitHub Issues and PRs, final report with a Test Strategy Document, presentation and demo | Repository, `doc/`, slides |

## Current status (November 21, 2026)

| Phase | Dates | Status |
| --- | --- | --- |
| Setup and ECC pilot | Nov 17–24 | Done: environment, isolation, four ECC components installed and executed, two pilot runs evaluated |
| Progress report | Nov 24 | Report, slides, and run sheet drafted |
| S1: note validation | Nov 25 – Dec 1 | Next |
| S2: ownership | Dec 2–8 | Planned |
| S3 and mutation analysis | Dec 9–15 | Planned |
| Final report and package | Dec 16–22 | Planned |

Pilot results (one specification: reject duplicate tag names):

- With the RED gate, 6 of 6 new-behavior tests failed before any code changed (1 of 4 without it).
- The hidden reference passes 10 of 10 on the fix and fails 5 on the original code.
- Mutation analysis: the agent's tests kill 40 of 41 non-equivalent mutants of the changed module.
- The ECC reviewers found no product defects.

Details are in [doc/progress-report/progress-report.md](doc/progress-report/progress-report.md).

## Quick start

| To | Go to |
| --- | --- |
| Understand the design | [doc/specification-driven-agentic-tdd-notegenius-ecc-integrated.md](doc/specification-driven-agentic-tdd-notegenius-ecc-integrated.md) |
| See the schedule and success criteria | [doc/project-execution-plan.md](doc/project-execution-plan.md) |
| Follow the procedures | [doc/detailed-execution-guide.md](doc/detailed-execution-guide.md) |
| Read the current results | [doc/progress-report/progress-report.md](doc/progress-report/progress-report.md) |
| Find a file or folder | [Structure.md](Structure.md) |
| Track attempts and agent status | Run `operator/dashboard/server.py`, then open `http://127.0.0.1:8765/`: running attempts first, finished ones with Open and Replay |
| Read these documents as one HTML page | Run `operator/build-docs.py` (needs pandoc and Chrome), then open `doc/html/index.html` |
| Check a decision | [operator/decisions.md](operator/decisions.md) |

Replay the pilot-02 result offline (needs the local NoteGenius workspace from the guide, no AI service):

```bash
operator/demo-replay.sh artifacts/pilot/pilot-02 app01/tests/agent/pilot_02
```

Expected: `13 passed` on the fixed code, then six `assert 500 == 400` failures with the change reverted.
