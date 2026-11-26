# Human review record: PILOT-06 attempt-01

Status: **decided by the student, 2026-11-26 (D47)**  
Pull request: [NoteGenius-refactored#9](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/9) (Issue [#8](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/8)). Frozen candidate `d5a8ebe`, TDD-result commit `a185969`, CI run 45780684240 (all jobs passed).  
Purpose (D46): verify the D45 workflow order before S1: local hidden-reference evaluation before the push, the attempt-summary comment posted when the PR opens and updated after CI, and the review isolation check, all run by `operator/run-pipeline.py`. Specification PILOT-03 v1; example reference PILOT-03 (released) and the pilot-05 property reference, both unchanged.  
Reviewer inputs: the CI review packet (specification, candidate diff and source, `tdd-check.json`, CI test, coverage, and mutation results); no hidden-reference files (D29).

## PR comments

| Comment | Link | Kept copy |
| --- | --- | --- |
| Attempt summary (D45) | [comment 7186237146](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/9#issuecomment-7186237146) | `pr-summary/01-open.md`, `02-ci.md`, `03-ci.md` |
| code-reviewer | [comment 7186290018](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/9#issuecomment-7186290018) | `review-code-reviewer.md` (verified equal) |
| pr-test-analyzer | [comment 7186296464](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/9#issuecomment-7186296464) | `review-pr-test-analyzer.md` (verified equal) |

Human comments on the PR: none yet.

## D45 acceptance criteria

| ID | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| B1 | Evaluation before the push; push refused without it | Pass: last evaluation run finished 08:08:27Z, push at 08:08:35Z; the refusal was shown in the scratch rehearsal R1 | `evaluation/`, `publish-record.json` |
| B2 | Summary comment posted when the PR opened, before the reviews started; counts only | Pass: posted 08:08:36Z; both review jobs started 08:09:26Z; no reference descriptions, gaps, or counterexamples | `pr-summary/01-open.md`, `ci/run-45780684240.json` |
| B3 | Reviewers read only their packet | Pass: tools `Read` only; 25 and 26 reads, all inside `packet/` | `review-isolation.json` |
| B4 | Comment updated after CI and every version kept | Pass: stage open, then ci twice (the second after the mutation triage); one comment edited in place | `pr-summary/record.json` |
| B5 | No hidden-reference content in the PR description or the branch | Pass: description lists only SHAs and paths; a search of the pushed branch for reference and property terms finds nothing | PR #9, branch `slice-pilot-06-tag-duplicates` |
| B6 | Dashboard shows the D45 stage order, summary link, and isolation; pilots 01-05 unchanged | Pass | dashboard check, 2026-11-26 |
| B7 | A failing hidden result does not stop the push | Pass in rehearsal R1 (a reference that failed on purpose still reached the TDD-result commit); pilot-06's own reference passed | guide F6 note |

The reviewers ran 50 seconds after the summary comment with the hidden counts was on the PR, and neither read anything outside its packet. This is the evidence that the comment does not reach them (D45).

## Findings and proposed dispositions

Pilots need no dispositions (D23); these are proposals.

| Finding | Claim (short) | Proposed disposition |
| --- | --- | --- |
| CR-01 / F4 | Check-then-write race returns 500 on simultaneous duplicates | Accepted as a limitation (same as pilot-04 CR-01 and pilot-05 Q-01) |
| F1 | Trimmed duplicate, other user's name, and case variant tested only with PATCH | Accepted as a minor gap; PROP-03 covers PUT with generated names and holds |
| F2, F3 | Mutants #7, #19, #20 survive | Accepted (equivalent); `evaluation/07-mutation/triage.md`, score 17/17 |
| F5 | MySQL collation could make names case-insensitive | Accepted as out of scope (specification) |
| F6 | RED and GREEN records in the packet carry no timestamps | Accepted as a tool improvement candidate: `tdd-check.json` excerpts could include each record's start time; the raw records hold them |
| F7 | All five REDs ran before one implementation change | Accepted (informational): the batched RED gate of D22 |
| F8 | One PATCH test does not check the response body | Accepted as a minor gap |
| F9 | Duplicate check filters by session user, not tag owner | Accepted as out of scope (equivalent through `get_queryset`) |

## Evaluation summary

| Check | Result |
| --- | --- |
| Agent run | 4 m 0 s, 55 turns, $1.05; RED gate pass, 5 of 5 valid RED, 8 characterization |
| Hidden reference examples | 12/12 on the candidate; 6/12 fail on the original code |
| Hidden reference properties | 3/3 hold on the candidate; 3/3 fail on the original code; repeat identical |
| Requirement mapping | 6/6 mandatory, 11/12 overall; REF-03 (optional) missing, as in pilot-03 to pilot-05 |
| Diff coverage | statements 9/9, branches 4/4 |
| Mutation, changed function | 17/17 after triage (17/20 before) |
| CI | tests (16 passed), mutation, both reviews passed |

Observation for the report: diff coverage is 100%, yet the surviving mutant #7 sits on the conditional expression `... if request else None`, whose `None` path no test runs. Coverage.py does not count a one-line conditional expression as a branch, so mutation analysis shows a path that diff coverage cannot (guide G1b).

## Workflow problems found by this pilot

1. The dashboard activity list labels the third summary version "updated (stage ci)" like the second; both are correct, since the summary was refreshed after the mutation triage. No change needed.
2. The `tdd-check.json` excerpts carry no timestamps for RED and GREEN records (F6). Candidate improvement before S1; not required by D45.

## Proposed decision (for the student)

Accept pilot-06 as verification of D45; no attempt-02. Update the summary with the decision, then close PR [#9](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/9) and Issue [#8](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/8) without merging, so `main` stays the baseline for S1. Release the pilot-05 property reference, which no further attempt uses (D20 rule, D44), and move its private records and pilot-06's into the attempt folders. Then commit the checkpoint (D41-D46 and later decisions, pilots 05 and 06, the D45 tools).

## Decision

Decided by the student on 2026-11-26 (D47): pilot-06 is accepted as verification of the D45 workflow order; no attempt-02. The summary comment records the decision (`pr-summary/04-decision.md`), and PR [#9](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/9) and Issue [#8](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/8) are closed without merging, so `main` stays the baseline for S1. Review dispositions stay the proposals above (D23). The pilot-05 property reference is released to `operator/released-references/pilot-05/`, and the private run records of pilots 05 and 06 are moved into their `evaluation/` folders. Finding F6 is applied: `tdd-check.json` excerpts now carry each record's start and finish time (D48).
