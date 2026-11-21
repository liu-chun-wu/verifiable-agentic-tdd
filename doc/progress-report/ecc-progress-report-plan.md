# ECC Progress Report and Demo Plan

Planning date: November 17, 2026  
Status: proposed topic and format; course slot and duration await confirmation

## 1. Recommended focus

**Proposed title: Evaluating ECC Support for Specification-Driven TDD in NoteGenius**

Analyze the ECC components relevant to this project and demonstrate one small, evidence-backed TDD run. Connect the analysis to concrete tests, observed failures, implementation changes, and remaining validation gaps.

The progress report should answer:

1. Which ECC components can be reused in the selected runtime?
2. What guidance or automation does each component actually provide?
3. Can the configured workflow produce a traceable RED–GREEN–REFACTOR cycle?
4. Which checks must the NoteGenius project add to assess correctness and test quality?

This is a feasibility and workflow analysis. A single pilot supports observations about that run; broader performance claims require additional experiments.

## 2. Requirement basis and open logistics

The [course description](../final-project-requirements/final-project-description.pdf), page 3, requests intermediate GitHub links, test results, team communications, and logs. Pages 2–3 also require final reporting and presentation evidence. The student has chosen a progress-report demo to satisfy the stated individual demonstration obligation.

Confirm early:

- Assigned progress-report/demo date and speaking time.
- Required report format, submission channel, and whether a recording is permitted.
- Whether ECC analysis plus a small testing demonstration meets the instructor's expectations.
- Whether the progress demo replaces the final live demo or whether a final presentation is still required.
- Any individual participation requirements if working in a team.

The progress report takes place on November 24 (D19). The demonstration uses the November 19–21 pilots, with the analysis shortened to fit.

## 3. ECC analysis work package

Inspect the [official ECC repository](https://github.com/affaan-m/ECC) at a pinned revision. The current project design names TDD, verification, and reviewer components as candidates; verify their files, invocation paths, runtime support, and observed behavior before presenting them as working integrations.

Build an analysis table with this structure:

| Candidate component | What to inspect | What to demonstrate or record |
| --- | --- | --- |
| TDD workflow / guide | Prompt or skill instructions, commands, hooks, runtime entry points | Actual invocation and whether the run creates and executes tests before implementation |
| Verification loop | How build, lint, tests, and coverage commands are selected and invoked | Actual commands, outputs, exit status, and missing checks |
| Code reviewer | Review inputs, execution context, output structure | One review result tied to the pilot changes |
| PR test analyzer | Availability and compatibility in the chosen runtime | Verified use if available; otherwise a documented integration gap |
| Language/framework reviewers | Applicability to the verified NoteGenius stack | Include only relevant, available components |

For every row, classify the evidence as **source-inspected**, **configured**, **executed**, or **unverified**. Record the ECC revision, local adaptations, execution environment, and source links. Source instructions alone establish intended behavior; execution logs establish what happened in the pilot.

Keep initial analysis focused on these components. Additional ECC features can be listed as outside the chosen scope.

## 4. Demo scenario

### Preferred scenario

Choose one confirmed note-validation rule with a small input boundary. If a title limit is selected, derive the exact limit and expected outcomes from a human-approved specification. Show valid, boundary, and invalid cases without inventing application requirements.

If the proposed behavior already works, select a confirmed missing behavior for the RED demonstration. Keep characterization tests as separate regression evidence.

### Demonstration sequence

1. Show the human-written specification and starting code revision.
2. Identify the ECC component and invocation used for the run.
3. Show the new test and its pre-implementation snapshot.
4. Show raw RED output and explain why the failure reflects the missing behavior.
5. Show the minimal implementation and GREEN output.
6. Show a small refactoring, if warranted, with passing regression results.
7. Show coverage and one requirement-to-test mapping.
8. Show a reviewer finding and its human disposition, or explicitly state that review is pending.
9. Identify what the pilot establishes and what the next formal slices will evaluate.

Run the full agent interaction before class and preserve its logs or recording. During class, replay short evidence excerpts and execute a deterministic final test command. This keeps the demonstration within the allotted time while retaining inspectable evidence of the original cycle.

Update 2026-11-21: the student dropped the in-class replay. Slide 7 shows the recorded cycle as shortened code, and `operator/demo-replay.sh` remains available for checking evidence.

Keep hidden references inaccessible to the implementation agent during collection. Reveal evaluation results only after freezing the run. A demo rerun that uses revealed requirements must be labeled as a replay rather than a fresh independent evaluation.

### Minimum acceptable progress demo

- A pinned ECC revision and a small source-backed component map.
- One executed test-first behavior cycle, or a documented failed attempt with actual output and a concrete recovery plan.
- The specification, test, implementation diff, and raw test results.
- A clear account of verified reuse, adaptations, and unresolved integration work.
- A dated next-step plan tied to December 22 completion.

Mutation testing and a fully automated PR review pipeline are optional for this progress report. Reserve them for the final evaluation if they threaten demo readiness.

## 5. Suggested presentation structure

Use the following eight-minute structure as a planning assumption and adapt it after the slot is confirmed.

| Time | Content | Evidence |
| --- | --- | --- |
| 0:00–0:45 | Project question and NoteGenius scope | One statement of the testing problem |
| 0:45–2:00 | ECC components selected and integration status | Component map, revision, source links |
| 2:00–4:30 | One TDD cycle | Specification, test snapshot, RED/GREEN output, implementation diff |
| 4:30–5:30 | Initial test-quality analysis | Requirement mapping, coverage counts, checked oracle |
| 5:30–6:30 | What requires project-specific validation | Hidden reference, TDD evidence capture, mutation analysis, human governance |
| 6:30–8:00 | Findings, limitations, and next milestones | Actual observations and December 22 schedule |

For a five-minute slot, shorten the component overview and show one test cycle plus one evaluation finding. For a longer slot, add the reviewer result or a controlled failure case.

Suggested slide outline:

1. Research question and system under test.
2. ECC component map: source, function, integration status.
3. Pilot specification and test design.
4. RED–GREEN evidence and implementation change.
5. Initial evaluation and limitations.
6. Remaining work and dated milestones.

## 6. Preparation schedule and outputs

| Target | Work | Output |
| --- | --- | --- |
| November 20 | Confirm reporting logistics; inspect ECC and NoteGenius setup | Questions resolved where possible; draft component map |
| November 21 | Finish ECC pilots and capture evidence; analyze the observed runs and integration gaps | Pilot manifests, source snapshots, raw logs, ECC analysis document, preliminary results table |
| November 22 | Finalize and rehearse progress materials | Report, slides, recording, tested local replay |
| November 24 (D19) | Present and collect instructor feedback | Submitted materials and feedback record |
| Next working session | Reconcile feedback with the final-project scope | Updated Issues and schedule; preserve the original pilot evidence |

Suggested output files are `ecc-component-analysis.md`, `progress-report.md`, `progress-demo-slides.pdf`, and `progress-demo-recording.mp4`. Create the actual presentation after the duration and format are confirmed.

The written progress report should include the GitHub link, objectives, completed work with artifact links, test results with counts, actual communications/decisions, unresolved problems, and next steps. Use a table of planned/started/completed/blocked work supported by evidence.

## 7. Results table to populate after execution

| Observation | Value to collect | Interpretation limit |
| --- | --- | --- |
| ECC components inspected/executed | Names, revision, invocation, status | Availability and behavior in this configuration |
| TDD cycles | Total, valid RED, invalid or unverified RED | Process evidence for the observed run |
| Test outcomes | Passed, failed, skipped, command | Results for the executed suite only |
| Requirement representation | Covered reference requirements / total | State first-pass or post-feedback status |
| Structural coverage | Statement/branch counts and module scope | Execution evidence; correctness needs separate checks |
| Human corrections | Oracle fixes, implementation feedback, specification revisions | Explain the intervention and affected results |
| Review findings, if available | Findings and human dispositions | Advisory evidence requiring validation |
| Execution/review effort | Approximate elapsed time and human review time | Descriptive measurement for the pilot |

Leave unavailable results marked as pending. Preserve an unsuccessful run and explain it honestly if it is the available progress evidence.

## 8. Rehearsal and fallback checklist

- [ ] Each claimed capability has a source reference or observed execution record.
- [ ] The demo uses the recorded environment and code revision.
- [ ] RED output demonstrates the intended behavioral failure.
- [ ] GREEN and regression outputs are preserved.
- [ ] Requirement counts have explicit denominators and checked oracles.
- [ ] Source inspection, planned behavior, and observed results are distinguishable.
- [ ] A short local test rerun works without live AI-service access.
- [ ] Recording, screenshots, and logs are available if network or runtime execution fails.
- [ ] The presentation fits the confirmed time slot.
- [ ] Remaining work connects directly to the final report and December 22 target.

## 9. Relationship to the final project

Reuse the ECC component map in the methods section, the pilot as feasibility evidence, and the logs as an example of the evidence format. Preserve the distinction between the pilot and formal slices. Use instructor feedback to refine the formal protocol before later collection where possible.

The final report will add the complete Test Strategy Document, results across the core slices, mutation analysis, before/after comparisons, and reflection on agent limitations and human validation effort. The progress report establishes a concrete starting point for that evaluation.
