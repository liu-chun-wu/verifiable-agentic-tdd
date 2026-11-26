# Project Execution Plan

Planning date: November 17, 2026  
Internal completion target: December 22, 2026  
Official deadline supplied by the student: December 29, 2026

## 1. Purpose and planning basis

Complete a Category 3 software-testing project on specification-driven agentic TDD for NoteGenius. Use ECC for the implementation and review workflows, and develop the project-specific validation process needed to assess TDD compliance, test completeness, and fault detection.

This plan draws on:

- [Course project description](final-project-requirements/final-project-description.pdf), pages 1–3.
- [Current project design](project-design.md).
- The student's decision to demonstrate during a progress report, provisionally focusing on ECC.

The course PDF lists progress reports in weeks 9–15 but gives no calendar dates. It also lists a final-session presentation. Confirm the progress-demo date, allotted time, submission format, and whether the progress demo satisfies the demonstration requirement while a final presentation remains required. Reserve preparation time for the final presentation until this is settled.

The dates below are planning targets. Repository implementation, baseline results, ECC compatibility, and completed experiments have not been established by this planning task.

## 2. Course requirements and project evidence

| Course requirement | Planned evidence | Completion target |
| --- | --- | --- |
| Clear project proposal, including team, category, goal, scope, tools, and risks | Check existing submission status; prepare or reconcile the required one-page PDF if outstanding | November 20; actual course due date must be confirmed |
| Technical depth in testing | TDD traces, test-design models, regression/coverage checks, mutation analysis for every slice | December 15 |
| Test completeness, reproducibility, measurable improvement | Frozen baseline, per-slice evaluations, reproduction instructions, before/after comparison | December 18 |
| GitHub repository containing code, artifacts, documentation | Repository structure, environment instructions, linked evidence | December 22 |
| Consistent contribution history from team members | Genuine commits throughout the work; contributor ownership if working as a team | Throughout |
| GitHub Issues and PRs | Issue per slice, linked PR, review record, recorded disposition | Throughout |
| Progress reports | GitHub link, test results, actual communications/decision records, execution logs | Each assigned reporting date |
| Final report with a Test Strategy Document section | Objectives, methods, results, findings; explicit risk assessment, equivalence partitions, boundary values, and test-case design | December 21 |
| Demo and presentation | ECC progress demo plus final presentation materials if required | Progress slot; final package by December 22 |

The reference rubric gives technical depth and testing quality 25% each, execution/collaboration 18%, report/presentation 20%, proposal 2%, and impact/challenge 10% (PDF, pages 2–3). Prioritize credible testing results and traceable work over extensive harness customization.

## 3. Scope and success criteria

### Core scope

Target three bounded improvement slices across two subsystems: note validation and authorization. Add the external AI boundary only if the core work is complete on schedule.

| Slice | Candidate behavior | Main test-design method | Selection condition |
| --- | --- | --- | --- |
| S1: note validation | One create/update validation rule, including relevant boundaries | Equivalence partitions and boundary values | Confirm the actual rule with the human specification owner |
| S2: ownership | Access to one resource operation by an owner, another user, or an unauthenticated caller | Decision table and negative tests | Confirm intended response and side effects |
| S3: related behavior or refactoring | A second operation, ownership consistency, or small extraction of shared policy | Regression/characterization tests and requirement mapping | Keep the change independently reviewable |
| S4: optional AI boundary | One provider failure or invalid-response behavior | Deterministic provider substitute and exception cases | Start only after the December 8 scope checkpoint permits it |

These are candidates, not claims of existing defects. Confirm NoteGenius's framework, language versions, current tests, and actual behavior before selecting exact changes.

### Completion criteria

- Three evaluated core slices across two subsystems, each with a specification, frozen independent reference, tests, implementation, and review record.
- Each required behavior has a traceable test with a checked oracle; explain every remaining gap or explicit scope decision.
- Relevant regressions pass, and every baseline failure has a recorded disposition.
- Statement and branch coverage are reported for the selected modules using a consistent measurement scope.
- Every formal slice reports diff coverage of the attempt's production changes by the agent-only suite, with each uncovered changed line or branch triaged (D41).
- Every formal slice has a mutation analysis of the module it changes, with survivor triage (D34).
- TDD process claims are supported by raw execution evidence and source snapshots.
- GitHub evidence, the final report, and reproducible demo materials are ready by December 22.

Structural coverage is supporting evidence without a threshold (D10): it is reported for a fixed module scope and never fails CI. Use 100% coverage of mandatory reference requirements as the acceptance target; coverage and mutation scores support human judgment rather than determining correctness alone.

## 4. Dated execution schedule

| Dates | Work | Exit evidence |
| --- | --- | --- |
| November 17–20 | Confirm course logistics and proposal status; inspect NoteGenius; establish clean baseline; inspect and pin ECC; choose the Claude Code model and effort level; draft risk assessment | Baseline revision and environment record, test/coverage results or explicit blockers, ECC component inventory, scope shortlist |
| November 21–24 | Configure the minimum ECC workflow; define evidence records; run pilots; choose formal slices; draft Test Strategy Document; deliver the progress report on November 24 (D19) | Reproducible pilot with RED/GREEN evidence, actual ECC invocation details, frozen formal protocol, progress slides and backup recording |
| November 25–December 1 | Execute S1; map tests to hidden requirements after freezing the first result; perform independent LLM and human reviews; record instructor feedback from the progress report | S1 evidence package, linked Issue/PR where authorized, feedback record |
| December 2–8 | Execute S2; apply human-authorized revisions; improve evidence collection only where needed | Authorization decision table, S2 results, findings and disposition log; December 8 scope decision |
| December 9–15 | Execute S3; complete mutation triage for every slice; finish regressions and integration; admit S4 only if already justified and affordable | Three evaluated slices, mutation survivor analysis, feature freeze on December 15 |
| December 16–18 | Reproduce results from documented environment; consolidate before/after metrics; analyze limitations and human effort | Reproduction record, consolidated tables, evidence index, report results draft |
| December 19–21 | Finish report and Test Strategy Document; reconcile repository links; rehearse presentation and demo | Complete submission candidate, checked citations and figures, working demo backup |
| December 22 | Final readiness review; package all deliverables; submit if the portal is available and submission is authorized | Submission-ready package and receipt if submitted |
| December 23–29 | Protected deadline buffer for submission logistics or essential corrections | Preserve December 22 package; record any subsequent changes |

The progress report takes place on November 24 (D19), before S1. It uses the pilot evidence; final-project work continues on the same schedule.

## 5. Initial setup and experimental protocol

### Baseline and ECC feasibility

1. Record the NoteGenius revision, supported runtime, dependency setup, test commands, and necessary service substitutes.
2. Run existing tests and collect coverage for the proposed modules. Record failures, skips, and environment limitations.
3. Record the ECC revision and inspect the actual TDD, verification, and review components available for the selected agent runtime.
4. Separate instruction-based guidance, executable hooks, and project-specific scripts in the component inventory. Verify each selected component with a small run.
5. Record adaptations, including green-state commits and separate TDD logs. Set up only the components needed for the pilot.

The [official ECC repository](https://github.com/affaan-m/ECC) is the source to inspect. Component names in the project design remain candidates until verified at the pinned revision. This planning task did not validate an installation or execute ECC.

### Per-slice procedure

Each formal slice runs in `NoteGenius-refactored` (D07) on one branch with one PR (D34). Every attempt follows the order fixed in D33 and revised in D45:

1. Create an Issue in `NoteGenius-refactored` defining the risk, scope, and acceptance criteria.
2. Have the human author or approve the specification and independently prepare the reference requirements and oracles before implementation.
3. Freeze and identify the specification and independent reference. Create the slice branch from `main` of `NoteGenius-refactored` after the previous slice's PR is merged (D34); its head is the attempt's start commit.
4. Give the implementation agent only the approved specification, the command sheet, the implementation prompt, and allowed code/context. Keep hidden references outside its readable workspace; an ignored file is still readable. The student writes the implementation prompt for formal slices; for setup and pilots, the operator assistant drafts it, and the student approves it before launch (D15).
5. Run an authorized TDD attempt under the RED gate (D16, D22): tests for every requirement first, a recorded RED for each test before any implementation change, then implementation for the requirements with a valid RED. Capture test changes before implementation, the behavior-related RED failures, GREEN output, refactoring, and regression output. The agent commits coherent green states locally and never pushes (D30).
6. Freeze the attempt before exposing reference gaps or feedback. The frozen candidate is the agent's last commit, identified by its SHA; the run manifest records the start commit and the frozen candidate (D33).
7. Run the TDD-evidence check locally (D33).
8. Evaluate the frozen candidate against the hidden reference locally, before the push (D45): reference example tests, properties (D41), agent-only coverage, and diff coverage. These results never enter CI, the review inputs, or the branch (D29). A failing result never stops or changes the push.
9. Commit the TDD-evidence result `tdd-check.json` and the approved specification under `review-input/<slice>/<attempt>/`, push the branch, and open the PR on the first attempt or update it on later ones (D30, D33). As soon as the PR opens, the operator pipeline posts one attempt-summary comment with the local results; until the reference is released it holds counts only (D45).
10. CI runs regression, statement and branch coverage, mutation testing of the changed module, and both LLM reviews, which post one comment each to the PR (D31, D32). Download the CI results and review transcripts into the attempt's evidence folder, check that each reviewer used only `Read` on packet files, and update the attempt-summary comment with the CI results, the review verdicts, and the requirement mapping and decision-rule evaluation, which the operator completes while CI runs (D45).
11. The human reviews the PR, comments on it, and records acceptance, rejection, or partial acceptance of each LLM finding. Copy every review and human comment into the attempt's `human-review.md`.
12. The human decides: approve and merge the PR into `main` (CI reruns tests, coverage, and mutation on `main`), or explicitly authorize another attempt on the same branch and PR. The attempt-summary comment records the decision. Preserve initial and revised results separately.

Human gates sit before the run (steps 1–4 and the launch authorization in step 5) and after it (the dispositions in step 11 and the decision in step 12). Between the launch and the human decision, steps 5–10 run without further approval: implementation, freeze, TDD-evidence check, local hidden-reference evaluation, push and PR with the summary comment, and CI with both LLM reviews (D25, D45). The run stops early only on a failure: a session error or timeout, a configuration-hash mismatch, or a failed RED-gate check. The reviewer prompt is fixed in the guide (Procedure I) and needs no per-run approval. Attempt and mutation time limits are set in D28.

If an agent helps prepare hidden references, use a separate context that does not later implement the slice; the human must validate the reference. Mark any exposure of the reference or feedback to the implementation agent and qualify subsequent completeness results accordingly.

Pilots debug the procedure or verify a change to the procedure or its tools (D24); for example, pilot-02 verified the RED gate and pilot-03 the workflow dashboard. Pilots ran before this workflow: uncommitted on a local branch, with local reviews from a review packet and no GitHub writes (D14, D23). Exclude pilots from formal aggregate results unless inclusion is explicitly decided before formal collection and the protocol is comparable.

## 6. Test strategy and measurement rules

| Question | Evidence and interpretation |
| --- | --- |
| Did the agent follow TDD? | Link each behavior cycle to pre-implementation tests/source snapshots, raw RED/GREEN output, and regression results. Import errors or broken environments do not count as valid behavioral RED. Record unknown or noncompliant cycles explicitly. |
| Are inputs represented? | Human-defined partitions and boundary cases mapped to test identifiers and assertions. |
| Are decisions represented? | Valid condition/action rows mapped to tests; document infeasible rules and exclusions. |
| Are requirements covered? | Count a requirement only when a test exercises the behavior and asserts its correct observable outcome. Preserve first-pass and post-feedback coverage separately. |
| Is code exercised? | Report statement and branch counts for a fixed module set; distinguish agent tests from combined agent/reference suites if both are run. |
| Did the agent's tests drive every changed line? | Report diff coverage: statements and branches the attempt changed, executed by the agent-only suite (D41). Expect 100% under the RED gate; triage each uncovered line or branch as untested code, unreachable or defensive code, or a refactor-only change. |
| Do tests detect faults? | Run mutation checks against the frozen agent-generated suite. Report killed, survived, invalid, timed-out, and excluded/equivalent mutants with reasons; disclose uncertainty in equivalence classification. |
| Is the implementation correct beyond the chosen examples? | From the first slice whose reference includes Hypothesis properties (D41; S1 uses example tests only), report example and property results separately and keep each shrunk counterexample. Triage counterexamples in behavior the specification leaves undefined as specification gaps. |
| Did quality improve? | Compare baseline and final behavior on the same relevant modules and evaluation cases; separate added code from existing-code coverage changes. |
| Did changes pass automated gates? | Every CI run on the slice branch, with the result for each frozen candidate marked (D34). |
| What did humans contribute? | Record oracle checks, additional findings, specification changes, revision triggers, and approximate review effort. |

Under the RED gate, a cycle is one test with its recorded RED observation. For RED Observation Rate, count every recorded behavior-development cycle in the declared scope; retain invalid or unverified observations in the denominator and report them separately. Report characterization tests separately because existing valid behavior can pass on first execution. State counting rules before formal runs to avoid selecting only successful cycles.

Use counts alongside percentages. Document mutation exclusions and unavailable metrics. Avoid causal claims that ECC outperforms another workflow: this plan evaluates one configured workflow and does not include a controlled comparison.

## 7. Evidence organization and reporting

Suggested deliverables:

```text
doc/
  final-project-requirements/   (course PDFs: project description, presentation and report guidelines)
  test-strategy.md
  ecc-component-analysis.md
  progress-report/              (progress report, its plan, run sheet, speech)
  final-report.md
operator/
  specifications/slice-01.md
  prompts/slice-01-attempt-01.txt
  decisions.md
artifacts/
  baseline/
  pilot/
  slice-01/
    attempt-01/
      run-manifest.json
      transcript.jsonl
      agent-records/          (tdd-log.jsonl, one folder per recorded command)
      evaluation/             (regression, coverage, mutation and triage)
      test-requirement-map.json
      ci/                     (downloaded CI results: junit, coverage, mutation)
      review-code-reviewer.md, review-pr-test-analyzer.md (and .jsonl, from CI)
      human-review.md         (dispositions, plus copies of every PR comment)
```

Operator tooling supports monitoring and demonstration only (D24): the workflow dashboard (`operator/dashboard/`) shows each attempt's stage and agent status live or as a replay, in the pilot layout or the formal layout with GitHub CI status (D38), and `operator/build-docs.py` renders the Markdown documents as one HTML page. Both read evidence and never change a run.

Store hidden references separately during execution and release them with final evidence after relevant implementation runs finish. The run manifest should identify code/specification revisions, ECC revision, model/runtime, commands, timestamps, scope, and artifact locations. Capture raw outputs in addition to agent-authored summaries.

Maintain one Issue per slice with linked PR and evidence; both live in `NoteGenius-refactored` (D07). The student is the only contributor (D01); during development, setup work and frozen evidence are committed directly to `main` of this repository (D27). This repository stays private and shared with the TAs until every formal attempt has finished, and each slice's hidden reference is released once that slice is finished (D35). Record actual contributions and decisions. Commit coherent green states and keep failed TDD observations in evidence artifacts. Remote writes in `NoteGenius-refactored` follow D30 (push and PR by the operator pipeline) and D32 (review comments by the CI reviewers).

## 8. Risk responses and checkpoints

| Risk or trigger | Response |
| --- | --- |
| Baseline cannot run by November 20 | Narrow to a runnable module, document the blocker, and preserve setup evidence |
| ECC integration consumes more than the pilot window | Freeze the smallest verified configuration; manually collect evidence; defer additional orchestration |
| No complete pilot by November 24 | Prioritize one demonstrable cycle and revise slice size immediately |
| S2 is incomplete on December 8 | Drop S4; narrow S3 while preserving two-subsystem coverage |
| Mutation execution is too expensive | Limit it to one small high-risk module and report scope and time budget |
| Agent lacks valid RED evidence | Report the process failure, preserve the run, and improve logging for the next authorized iteration |
| Hidden reference is exposed | Mark the run as exposed; separate later results from the initial evaluation |
| Progress slot occurs early or live execution fails | Use the pilot and clearly labeled recorded evidence, then rerun a short deterministic check |
| New work threatens December 15 freeze | Defer optional scope and prioritize evaluation, report quality, and reproducibility |

## 9. Final readiness checklist for December 22

- [ ] Required course deliverables and demo obligations have been reconciled.
- [ ] Repository setup and test instructions work from the documented starting point.
- [ ] Each slice links specification, tests, results, reviews, and GitHub evidence.
- [ ] Hidden-reference provenance and exposure status are documented.
- [ ] First-pass and revised measurements remain distinguishable.
- [ ] The report includes the required Test Strategy Document section.
- [ ] Baseline/final comparisons include scopes, counts, exclusions, and limitations.
- [ ] Every reported result points to preserved evidence.
- [ ] Presentation, short demo, and backup recording are ready.
- [ ] Submission package is complete; receipt is preserved if submission has occurred.
