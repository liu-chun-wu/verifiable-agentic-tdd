# Verifiable Agentic TDD: A Case Study on NoteGenius

## 1. Project Overview

**Project Title:** Verifiable Agentic TDD: A Case Study on NoteGenius (short title: Verifiable Agentic TDD, decision D42)  
**Category:** Category 3 — Test-Driven Development / Testing Your Own Project  
**System Under Test:** NoteGenius  
**Repository:** https://github.com/liu-chun-wu/NoteGenius (implementation work happens in its full-history copy `NoteGenius-refactored`, decision D07)  
**Agent Harness:** ECC (`affaan-m/ECC`)

This project evaluates how effectively an implementation agent can perform test-driven development when the desired behavior is defined externally through a human-written specification.

ECC is used as the underlying agent engineering harness. Existing ECC components provide reusable support for test-first development, Red–Green–Refactor execution, verification, coverage checking, pull-request review, and language/framework-specific review. The project therefore focuses its implementation effort on the validation and governance layer rather than rebuilding a coding-agent pipeline.

For each improvement slice, a human defines the specification and independent validation criteria. The implementation agent then performs the development work autonomously through repeated Red–Green–Refactor cycles using the reusable TDD workflow provided by ECC.

After an improvement slice is completed, project-specific quality gates evaluate the resulting tests and implementation. These gates include regression testing, statement and branch coverage, diff coverage of the attempt's changes, test-requirement coverage, decision-rule coverage, selected mutation testing, and TDD-process evidence. An independent LLM reviewer runs in CI and posts advisory findings to the pull request, using the specification, code changes, generated tests, TDD-process evidence, and CI quality results; it receives nothing derived from the hidden validation reference (decision D29). A human reviewer retains authority over correctness, specification revision, iteration control, and merge approval.

The main project question is:

> How can the quality and correctness of specification-driven agentic TDD be systematically evaluated using software testing criteria?

## 2. Core Design Principles

### 2.1 Human-Written Specification

Each improvement slice begins with a human-written specification. The specification defines:

- functional requirements;
- acceptance criteria;
- input and output constraints;
- expected observable behavior;
- relevant invariants;
- known risk areas.

The specification is the implementation agent's primary source of intended behavior.

### 2.2 Independent Validation Reference

The human reviewer prepares an independent validation reference for selected improvement slices. It may include:

- equivalence partitions;
- boundary values;
- decision-table rules;
- test requirements;
- expected oracles;
- property-based tests (decision D41).

Property-based tests state general rules from the specification, such as "every title longer than 200 characters is rejected," and check them against many generated inputs with Hypothesis. They widen the reference beyond the inputs the human picked, while example tests pin down exact behavior at known boundaries. They belong to the hidden reference only; the implementation agent's workflow does not change. Each property must follow from the approved public specification, and a counterexample in behavior the specification leaves undefined is triaged as a specification gap and kept out of the agent-fault count. Property runs are reproducible (`derandomize=True` or a fixed seed, a fixed `max_examples`), and every shrunk counterexample is kept in the evaluation records.

These validation artifacts remain hidden from the implementation agent when they are used to evaluate the completeness and correctness of agent-generated tests.

This separation supports a meaningful comparison between:

```text
Human-defined test requirements
                vs.
Agent-generated test suite
```

### 2.3 ECC-Based Agentic TDD Execution

The project reuses ECC's existing TDD-oriented workflow instead of implementing a new coding-agent infrastructure.

The implementation agent is responsible for the complete inner TDD cycle, organized around a RED gate (decisions D16 and D22):

1. derive tests for every requirement and stated definition in the specification, before any implementation change;
2. execute each test and record its RED observation, still before any implementation change;
3. classify each observation: a valid behavioral failure continues the cycle; a test that already passes is recorded as characterization when the behavior exists, or is revised and recorded again when it is inadequate; an environment failure is repaired and recorded again;
4. after every requirement is classified, implement the minimum code for the requirements with a valid RED;
5. execute those tests again and observe GREEN;
6. refactor the implementation while preserving behavior;
7. run regression tests.

No implementation change happens without an observed valid RED for the requirement it serves. Writing the whole test list first keeps one change from satisfying later requirements whose tests never failed. Pilot-01 showed that failure mode, with an observed RED in 1 of 7 cycles; pilots 02 and 03 recorded a valid RED or a characterization classification for every test.

ECC provides reusable support for this execution model through components such as:

- `tdd-workflow` / `tdd-guide` for test-first Red–Green–Refactor execution;
- `verification-loop` for build, lint, test, coverage, and related verification;
- `code-reviewer` for general code-quality review;
- `pr-test-analyzer` for pull-request test-quality and behavioral-coverage review;
- Python- and Django-oriented review agents where applicable.

The project may adapt ECC defaults to fit the experimental design. In particular, TDD evidence is preserved in dedicated logs while Git commits remain in coherent green states.

### 2.4 Test-Guided Refactoring of Existing Code

Existing behavior can require characterization tests or regression tests before refactoring. These tests create a safety net for structural changes in legacy portions of NoteGenius.

Refactoring remains part of the TDD workflow and may target issues such as:

- duplicated authorization logic;
- business logic coupled to HTTP views;
- direct dependencies on external AI services;
- poor isolation of domain logic;
- code that is difficult to mock or test deterministically.

### 2.5 Human-Governed Validation

The human reviewer owns:

- the specification;
- correctness criteria;
- oracle validation;
- independent test requirements;
- interpretation of quality evidence;
- feedback;
- iteration triggers;
- merge approval.

The implementation agent owns execution autonomy within an authorized iteration. The LLM reviewer provides advisory findings only.

## 3. ECC Reuse and Project-Specific Extensions

The project separates reusable agent infrastructure from project-specific testing work.

| Capability | Source | Project Treatment |
| --- | --- | --- |
| Red–Green–Refactor execution | ECC `tdd-workflow` / `tdd-guide` | Reuse |
| Test-first workflow guidance | ECC | Reuse |
| Build, lint, test, and coverage verification | ECC `verification-loop` | Reuse and configure for NoteGenius |
| General code review | ECC `code-reviewer` | Reuse |
| PR test-quality review | ECC `pr-test-analyzer` | Reuse |
| Python / Django review | ECC reviewer agents | Reuse when applicable |
| TDD execution evidence | ECC workflow concepts | Reuse and adapt |
| Human-written specification protocol | Project-specific | Design |
| Hidden validation reference | Project-specific | Design |
| Equivalence-partition evaluation | Project-specific | Design |
| Boundary-value evaluation | Project-specific | Design |
| Decision-rule coverage | Project-specific | Design |
| Test-requirement coverage | Project-specific | Design |
| Mutation-testing integration | Project-specific | Integrate existing mutation tool |
| RED Observation Rate | Project-specific | Derive from TDD evidence |
| Human-only iteration trigger | Project-specific | Design |
| CI-to-review orchestration | Project-specific | Design |
| Structured LLM review PR comment | ECC reviewer + project glue | Integrate |
| Final evaluation metrics | Project-specific | Design and report |

The project therefore treats ECC as infrastructure. The primary project contribution is the validation layer used to determine whether the agent actually followed TDD and whether the generated tests are complete and effective.

## 4. Inner Agentic TDD Loop

```mermaid
flowchart TD
    A["Receive the current human-written specification"]
    B["Write tests for every requirement<br/>and stated definition"]
    C["Record a RED run for each test<br/>(before any implementation change)"]
    D{"How did each test behave?"}
    E["Valid behavioral failure:<br/>requirement enters implementation"]
    F["Already passing, behavior exists:<br/>record as characterization; cycle stops"]
    G["Inadequate test or environment failure:<br/>revise or repair, record a new RED"]
    H{"Is every requirement classified?"}
    I["Implement the minimum change for<br/>requirements with a valid RED"]
    J["Execute those tests"]
    K{"Are they GREEN?"}
    L["Record GREEN evidence"]
    M["Refactor while preserving behavior"]
    N["Run regression verification"]
    O["Create a coherent green-state commit"]

    A --> B
    B --> C
    C --> D
    D -->|"Failed for the right reason"| E
    D -->|"Passed"| F
    D -->|"Wrong reason"| G
    G --> C
    E --> H
    F --> H
    H -->|"No"| C
    H -->|"Yes"| I
    I --> J
    J --> K
    K -->|"No"| I
    K -->|"Yes"| L
    L --> M
    M --> N
    N --> O
```

The RED gate (decisions D16 and D22) keeps every implementation change behind an observed failing test. Each meaningful Git commit represents a coherent green state. RED and GREEN observations are stored as TDD evidence rather than as intentionally failing Git commits.

This policy adapts the reusable ECC TDD workflow to the project governance model while preserving explicit proof that tests failed before the corresponding implementation was added.

## 5. Outer Human–Agent Improvement Loop

One improvement slice maps to one branch and one pull request in `NoteGenius-refactored` (decisions D07 and D34). Each attempt runs the order below (decisions D33 and D45).

```mermaid
flowchart TD
    A["Human writes the specification"]
    B["Human prepares hidden validation criteria"]
    C["Create the slice branch from main of NoteGenius-refactored"]
    D["ECC-based implementation agent executes the inner TDD loop"]
    E["Agent creates one or more green-state commits locally"]
    F["Freeze: the agent's last commit is the frozen candidate"]
    G["Local TDD-evidence check"]
    K["Local hidden-reference evaluation<br/>(examples, properties, diff coverage)"]
    H["Operator pipeline commits the TDD result, pushes, opens or updates the pull request,<br/>and posts the attempt-summary comment"]
    I["CI: tests, statement and branch coverage, mutation testing"]
    J["CI: ECC-based LLM reviewers post advisory comments"]
    Q["Summary comment updated: CI results, review verdicts, requirement mapping"]
    L["Human reviews the PR, comments, and all evidence"]
    M{"Human decision"}
    N["Merge the pull request into main"]
    O["Human provides implementation feedback or revises the specification"]
    P["Human explicitly triggers the next attempt on the same branch"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> K
    K --> H
    H --> I
    I --> J
    J --> Q
    Q --> L
    L --> M
    M -->|"Approve"| N
    M -->|"Request changes"| O
    O --> P
    P --> D
```

The implementation agent commits locally and has no GitHub access. The operator pipeline pushes the agent's commits together with the TDD-evidence result, so each attempt reaches the pull request once, complete (decision D30). From the launch to the human decision, these steps run without approval gates (decision D25).

The hidden-reference evaluation runs before the push, so its counts appear in the attempt-summary comment as soon as the pull request opens (decision D45). The comment gathers every metric of the attempt in one place. It stays a comment, outside the pull-request description and the branch, so neither the implementation agent nor the LLM reviewers can read it, and until the slice's reference is released it holds counts only.

The LLM reviewer cannot trigger a new development iteration. CI results and reviewer findings are evidence for the human reviewer. Only the human reviewer can authorize another agent TDD cycle.

## 6. CI and Quality Evaluation

### 6.1 Local Checks Before the Pull Request

No separate pre-PR verification step runs (decision D30). Inside the attempt, the implementation agent runs its own tests, regression suite, and ECC `verification-loop` as part of the inner TDD loop.

After the freeze, the operator runs the TDD-evidence check locally. It verifies, from the recorded snapshots and command records, that every behavior test has a valid RED before any implementation change, followed by GREEN and regression results. Its result, `tdd-check.json`, is committed on top of the frozen candidate together with the approved public specification, and both are pushed with the agent's commits.

### 6.2 CI Quality Evaluation

GitHub Actions in `NoteGenius-refactored` runs on two events (decision D31):

| Event | Jobs |
| --- | --- |
| Pull request opened or updated | Full regression suite, statement and branch coverage, mutation testing of the module the slice changes, both LLM reviews |
| Push to `main` (merged pull request) | Full regression suite, statement and branch coverage, mutation testing |

Only failing tests fail a run. Coverage is supporting evidence without a threshold (decision D10), and mutation results are reported without failing the run, because survivor triage is a human step.

Metrics that depend on the hidden validation reference run locally and never in CI:

- test-requirement coverage;
- decision-rule coverage where applicable;
- equivalence-partition and boundary-value coverage;
- execution of the hidden reference tests.

The CI results become input to the LLM reviewer and the human reviewer. The local reference results go to the human reviewer only.

### 6.3 Why Multiple Validation Methods Are Required

Each metric answers a different testing question.

| Method | Main Question |
| --- | --- |
| RED / GREEN evidence | Did the agent actually follow the TDD process? |
| Diff coverage | Did the agent's own tests execute every line and branch the agent wrote? |
| Statement coverage | Did the tests execute the implementation statements? |
| Branch coverage | Did the tests exercise decision outcomes? |
| Equivalence partitioning | Did the test suite represent relevant input classes? |
| Boundary-value analysis | Did the test suite exercise important boundaries? |
| Decision-rule coverage | Did the tests cover relevant condition/action combinations? |
| Test-requirement coverage | How much of the human-derived reference test model did the agent cover? |
| Mutation testing | Can the tests distinguish faulty implementations from the correct implementation? |
| Hidden-reference property tests | Does the implementation satisfy the specification's general rules across generated inputs? |
| Human oracle validation | Are the expected results themselves correct? |
| Regression testing | Did changes preserve required existing behavior? |

Coverage alone is treated as structural evidence rather than proof of fault-detection effectiveness.

## 7. LLM Code Review

The project reuses ECC review capabilities as the basis of an independent advisory review stage.

The review runs in CI on every pull-request update (decisions D31 and D32), with the adapted ECC agents `code-reviewer` and `pr-test-analyzer` in fresh Claude Code sessions.

The LLM reviewer receives:

- the current specification;
- the attempt's diff, from its start commit to the frozen candidate;
- agent-generated tests;
- implementation changes;
- the TDD-evidence check result, with short excerpts of each RED and GREEN run and the start and finish time of every record (decisions D36 and D48);
- regression results;
- statement and branch coverage;
- mutation-testing results.

The reviewer receives nothing derived from the hidden validation reference, such as requirement mappings or reference test results (decision D29). Its findings therefore measure what it detects independently of the human reference. The hidden-reference counts on the pull request sit in the attempt-summary comment, which the reviewer cannot read: it has only the `Read` tool on its packet, and each review transcript is checked for that after the run (decision D45).

The reviewer evaluates:

- specification compliance;
- missing test cases;
- weak or vacuous assertions;
- assertion echo;
- over-mocking;
- boundary and exception coverage;
- authorization and ownership risks;
- architecture and testability issues;
- suspicious surviving mutants;
- code duplication and unnecessary coupling.

Each reviewer posts one structured comment to the pull request, labeled with the attempt ID, the frozen candidate SHA, and the TDD-result commit SHA. The human reviewer also comments on the pull request; all comments are copied into the attempt's human-review record before the decision.

Example:

```text
Spec Compliance
- PASS / CONCERN

Test Requirement Gaps
- Missing cases or incomplete behaviors

Test Quality
- Coverage observations
- Mutation observations
- Assertion quality

Code Quality
- Coupling
- Duplication
- Testability concerns

Recommendation
- Advisory findings only
```

The reviewer has no authority to trigger the implementation agent, revise the specification, or approve the pull request.

## 8. Human Review

The human reviewer evaluates the complete improvement slice using:

- specification compliance;
- correctness of test oracles;
- equivalence-partition coverage;
- boundary-value coverage;
- decision-table rule coverage;
- test-requirement coverage;
- generated test quality;
- statement and branch coverage;
- mutation score;
- RED / GREEN evidence;
- regression results;
- implementation quality;
- refactoring quality;
- LLM review findings.

Human feedback is classified into two categories.

### 8.1 Implementation Feedback

The current specification remains valid, but the implementation agent did not satisfy it correctly.

Examples include:

- a missing required test;
- an incorrect implementation;
- insufficient handling of an existing acceptance criterion;
- incomplete regression coverage.

The human reviewer may explicitly trigger another agent TDD iteration using the same specification.

### 8.2 Specification Revision

The review reveals that the specification itself is incomplete or ambiguous.

The human reviewer updates the specification before explicitly triggering the next agent iteration.

## 9. Commit and Pull Request Strategy

### 9.1 Commit Policy

The implementation agent may create one or more commits within an attempt. It commits locally; the operator pipeline pushes them (decision D30).

Each commit represents a coherent green state. RED observations are stored as evidence records and never committed, because a commit with failing tests is not a green state. A commit may contain evidence from several internal Red–Green–Refactor cycles.

An attempt is the range of commits from its start commit to the frozen candidate, the agent's last commit. The operator then adds one TDD-result commit. The run manifest records all three SHAs (decision D33).

Examples:

```text
feat(note): enforce title validation with tests
fix(auth): enforce note ownership
refactor(ai): isolate the Gemini provider behind a service boundary
```

### 9.2 TDD Evidence

TDD execution evidence is stored separately from Git commit history. Raw records stay in the final-project repository; `NoteGenius-refactored` receives only the summary `review-input/<slice>/<attempt>/tdd-check.json` and the approved specification, for the CI reviewer.

Possible artifacts include:

```text
artifacts/
  slice-01/
    tdd-log.json
    coverage.json
    mutation.json
    test-requirement-map.json
```

The TDD log records:

- test created;
- RED command and result;
- reason the RED result is valid;
- implementation change;
- GREEN command and result;
- refactoring step;
- regression result.

### 9.3 Pull Request Policy

One improvement slice corresponds to one branch and one pull request (decision D34).

A pull request can contain several green-state commits and several human-triggered revisions before final approval. Each revision is a new attempt on the same branch; its commits, CI results, review comments, and attempt-summary comment carry its attempt ID and commit SHAs (decisions D34 and D45). Each slice's pull request is merged into `main` before the next slice branches from it.

## 10. Evaluation Strategy

The project evaluates three main dimensions: TDD process compliance, test quality and effectiveness, and human–agent interaction.

### 10.1 TDD Process Compliance

#### RED Observation Rate

Measures whether generated tests genuinely fail before the corresponding implementation is added. Under the RED gate (Section 2.3), a cycle is one test with its recorded RED observation. Behavior-development cycles form the denominator, including invalid or unverified observations; characterization tests are reported separately.

$RedObservationRate = BehaviorCyclesWithValidRED / BehaviorDevelopmentCycles$

ECC provides the execution workflow and evidence structure; the project derives the aggregate metric from those records.

#### Number of TDD Cycles

Records, for each slice, the number of tests in each classification (behavior development, characterization, post-implementation) and the number of RED-gate rounds. A round is one pass of test list, RED gate, implementation, and GREEN; a human-authorized revision starts a new attempt.

#### Diff Coverage of the Attempt's Changes

Measures whether the agent's own tests execute the production code the attempt added or modified (decision D41). Under the RED gate, every changed line exists because a failing test demanded it, so the expected result is 100%. Changed lines are the added lines of the diff from the start commit to the frozen candidate, test files excluded; the suite is the agent-only suite. A branch counts when its source line is a changed line.

$DiffStatementCoverage = CoveredChangedStatements / ChangedStatements$

$DiffBranchCoverage = CoveredChangedBranches / ChangedBranches$

Like structural coverage, diff coverage has no threshold (decision D10). The human triages each uncovered changed line or branch as untested code (a TDD-discipline finding against D16), unreachable or defensive code, or a refactor-only change. Coverage shows that code ran; mutation testing (Section 10.3) shows whether the tests check what they run.

#### CI Pass and Failure History

Records whether agent-created changes satisfy automated project gates. It counts every CI run on the slice branch and marks the result for each attempt's frozen candidate (decision D34).

#### Optional Agent Reliability Metrics

ECC evaluation mechanisms such as pass@k or repeated-run stability may be used as supporting evidence if time permits. They are secondary to the software-testing metrics in this project.

### 10.2 Test Design Completeness

#### Test-Requirement Coverage

Measures how many human-defined reference requirements are represented by agent-generated tests.

$TestRequirementCoverage = CoveredReferenceRequirements / TotalReferenceRequirements$

#### Decision-Rule Coverage

Measures how many valid human-defined decision-table rules are represented by tests.

$DecisionRuleCoverage = CoveredDecisionRules / TotalDecisionRules$

#### Equivalence-Partition Coverage

Measures whether the test suite covers the relevant human-defined input partitions.

#### Boundary-Value Coverage

Measures whether required boundary values and adjacent cases are exercised.

### 10.3 Test Effectiveness

#### Statement Coverage

Measures the percentage of executable statements exercised by the test suite.

#### Branch Coverage

Measures the percentage of decision outcomes exercised by the test suite.

#### Mutation Score

Measures the ability of the test suite to detect injected implementation faults.

$MutationScore = KilledMutants / NonEquivalentMutants$

Every formal slice receives mutation testing of the module it changes, which keeps the workload bounded (decision D34). The attempt's mutation summary records the target module. The score counts the mutants of the functions the attempt changed; mutants of the module's other functions are reported separately as outside the attempt's scope (decision D37).

#### Defects Found and Fixed

Records real defects revealed during the project and the regression tests created for them.

### 10.4 Human–Agent Interaction

#### LLM Review Findings

Records the number and categories of issues reported by the independent LLM reviewer.

#### Human Acceptance of LLM Findings

Each LLM finding can be classified as:

- accepted;
- partially accepted;
- rejected.

An optional measure is:

$ReviewFindingAcceptanceRate = HumanAcceptedFindings / TotalLLMFindings$

#### Human Additional Findings

Records issues identified by the human reviewer that the LLM reviewer did not report.

#### Human-Triggered Revisions

Records the number of improvement iterations explicitly requested by the human reviewer.

## 11. Target Improvement Areas

The project focuses on a limited number of high-risk NoteGenius subsystems.

### 11.1 Authentication and Authorization

Potential targets include:

- authentication behavior;
- authorization decisions;
- object ownership;
- cross-user resource access;
- permission logic duplication.

### 11.2 Note Domain Logic

Potential targets include:

- note creation and update;
- validation rules;
- title-length boundaries;
- ownership constraints;
- parent-child note relationships;
- invalid input handling.

### 11.3 External AI Service Boundary

Potential targets include:

- deterministic mocking of Gemini responses;
- service failures;
- timeout behavior;
- invalid responses;
- separation between application logic and external provider code.

## 12. Scope Control

The project uses the following scope constraints:

- one system under test: NoteGenius;
- two to three high-risk subsystems;
- ECC as the reusable agent harness;
- one implementation-agent workflow;
- one independent LLM code-review stage, run in CI on the pull request, with no review agent before the pull request;
- one human-controlled outer review loop;
- mutation testing on every formal slice, limited to the module the slice changes;
- project-specific evaluation metrics rather than a new general-purpose coding agent;
- no requirement for full-system 100% coverage;
- no requirement for fully autonomous merge decisions;
- no LLM-triggered development iterations.

These limits keep the project suitable for a final-project workload while preserving meaningful software-testing depth.

## 13. Expected Deliverables

The final project should produce:

- the improved NoteGenius repository;
- documentation of the ECC components reused by the project;
- project-specific ECC configuration or wrapper logic;
- human-written specifications for each improvement slice;
- independent validation references;
- agent-generated tests and implementations;
- TDD execution logs;
- CI configuration;
- regression and structural coverage reports;
- test-requirement and decision-rule coverage reports;
- mutation-testing reports for every slice;
- LLM code-review comments;
- human-review records;
- GitHub Issues, branches, commits, pull requests, and merge history;
- before-and-after quality measurements;
- a reflective analysis of agent strengths, limitations, test effectiveness, and human validation effort.

## 14. Final Workflow Summary

```mermaid
flowchart LR
    A["Human Specification"]
    B["ECC Agent Harness"]
    C["Agentic TDD<br/>RED → GREEN → REFACTOR"]
    D["Local Green Commits"]
    E["Local TDD-Evidence Check"]
    I["Local Hidden-Reference Evaluation<br/>Examples + Properties + Diff Coverage"]
    F["Push, Pull Request,<br/>Attempt-Summary Comment"]
    G["CI<br/>Tests + Coverage + Mutation"]
    H["ECC-Based LLM Review in CI"]
    J["Human Review"]
    K{"Approve?"}
    L["Merge"]
    M["Human Feedback or Specification Revision"]
    N["Human Trigger"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> I
    I --> F
    F --> G
    G --> H
    H --> J
    J --> K
    K -->|"Yes"| L
    K -->|"No"| M
    M --> N
    N --> B
```

The final governance model is:

**Human:** specification, correctness criteria, hidden validation reference, oracle validation, feedback, iteration control, and merge authority.  
**ECC-based Implementation Agent:** test generation, TDD execution, implementation, refactoring, regression execution, and reusable verification support.  
**Project Evaluation Layer:** systematic software-testing metrics used to evaluate TDD process compliance, test-design completeness, and test effectiveness.  
**ECC-based LLM Reviewer:** advisory code and test review in CI using the specification, diff, tests, TDD-process evidence, and CI quality results, without hidden-reference results.  
**CI:** tests, statement and branch coverage, mutation testing, and the LLM review on each pull-request update; tests, coverage, and mutation testing on each merge to `main`.  
