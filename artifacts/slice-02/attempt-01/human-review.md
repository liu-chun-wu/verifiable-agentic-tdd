# Human review record: S2 attempt-01

Status: **decided by the student, 2026-12-26 (D52): accepted**  
Pull request: [NoteGenius-refactored#14](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/14) (Issue [#13](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/13)). Frozen candidate `a61e5cf`, TDD-result commit `f9788af`, CI run 51948463237 (all jobs passed).  
Specification S2 v1 (`operator/specifications/slice-02.md`); hidden reference S2-REF v1, 28 example rows, unreleased at review time (D51).  
Reviewer inputs: the CI review packet (specification, candidate diff and source, `tdd-check.json`, CI test, coverage, and mutation results); no hidden-reference files (D29). The student saw the hidden-reference result before reading the reviews, so the human findings below were made with it visible (D45).

## PR comments

| Comment | Link | Kept copy |
| --- | --- | --- |
| Attempt summary (D45) | [comment 8093091829](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/14#issuecomment-8093091829) | `pr-summary/01-open.md`, `02-ci.md`, `03-ci.md` (current text equals `03-ci.md` apart from a trailing newline) |
| code-reviewer | [comment 8093157798](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/14#issuecomment-8093157798) | `review-code-reviewer.md` (contained verbatim; the comment adds a header line) |
| pr-test-analyzer | [comment 8093174552](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/14#issuecomment-8093174552) | `review-pr-test-analyzer.md` (contained verbatim; the comment adds a header line) |

Human comments on the PR: none. The student gave the decision in the operator chat on 2026-12-26.

## Specification acceptance criteria

| ID | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| AC1 | Each of S2-R1 to S2-R6 has an agent test that checks status, response, and stored state | Pass | `test-requirement-map.json`; pr-test-analyzer section 1 |
| AC2 | Every new-behavior test fails on the starting revision before any implementation change; existing behavior is logged as characterization | Pass: 10 valid behavioral REDs (last at 12:30:49Z), first implementation change seen at 12:31:35Z; 12 characterization tests | `tdd-check.json` |
| AC3 | The full suite passes on the frozen candidate | Pass: 55 passed locally and in CI | `evaluation/`, `ci/` |

## Evaluation summary

| Check | Result |
| --- | --- |
| Agent run | 5 m 31 s, 78 turns, $2.07; one implementation file changed (`app01/views.py`, new `NoteImageViewSet.get_queryset`) |
| Hidden reference | 28/28 on the candidate; 11/28 fail on the starting revision |
| Requirement mapping | Mandatory 19/19, all 27/28; REF-18 (optional) has no matching agent test |
| Diff coverage | Statements 3/3, no changed branches |
| Mutation, changed functions | 5/5 killed, no triage needed; `evaluation/07-mutation/triage.md` covers the survivors outside the change |
| Review isolation | Pass: 26 and 31 `Read` calls, all inside the packet |

## Findings and dispositions

| Finding | Claim (short) | Disposition |
| --- | --- | --- |
| CR-01 / F-01 / F-05 | The S2-R1 and S2-R4 tests check the response body weakly or not at all | Accepted as a minor gap. The S2-R5 tests check the full body against the missing-id case, so every requirement has a test that checks status, response, and stored state (AC1) |
| CR-02 | The mutation `survivors/` folder also holds the 107 "no tests" mutants | Accepted (tooling note). Not a candidate defect; the triage counts survivors by status from `results.txt` |
| CR-03 / F-02 | `perform_create` #12-#14 survive; they change only the 400 error text | Accepted as equivalent under the specification, which leaves the error text unspecified (triage) |
| F-03 | `NoteViewSet.perform_destroy` #6-#7 survive | Accepted: unreachable through the API, because `NoteViewSet.get_queryset` already returns 404 for another user's note (triage). Unchanged code |
| Q-01 | Stored image files are served under `/media/` without an access check | **Accepted as a known limitation (L1).** Confirmed by the operator on a scratch copy of the candidate: with `DEBUG = True`, `Test/urls.py` serves `/media/note_images/<original file name>` to a logged-out client. The specification covers only `/api/note-images/`, so the candidate meets it as written. A fix needs a design change (serving files through an ownership check, or unguessable file names), which is outside S2 |
| F-04 | The S2-R3 tests do not compare `uploaded_at` with the stored value or check that the new file exists in storage | Accepted as a minor gap; the hidden reference passes |
| F-06 | An upload with a non-numeric `note` returns 500 | **Accepted as a known limitation (L2).** Confirmed by the operator on a scratch copy: `note="abc"` gives HTTP 500. The behavior existed on the starting revision, and S2-R6 does not cover it |
| F-07 | The image list has no ordering | Accepted (informational): unchanged from the starting revision; the specification defines no order |
| F-08 | All 10 REDs came before one implementation edit | Accepted (informational): the batched RED gate of D16 and D22 allows this. Here one queryset filter covers S2-R2, S2-R4, and S2-R5, and mutation analysis killed all 5 mutants of the changed function |
| F-09 | The mutation run used only the S2 agent tests | Accepted (informational): this is the designed killing suite; "no tests" means out of scope for this run |
| F-10 | The raw RED/GREEN logs are not in the review packet | Accepted (informational): the packet holds excerpts by design; the raw logs are kept in `agent-records/` and checked by `tdd-check.py` |

## Human additional findings

| ID | Finding | Disposition |
| --- | --- | --- |
| H1 | REF-18 (optional: another user sends an empty PATCH) has no matching agent test. The agent's S2-R4 PATCH test sends a new image | Accepted as a minor gap. The candidate passes REF-18, and the 404 comes from the queryset before the request body is read |

## Known limitations recorded with the acceptance

1. **L1:** stored image files stay reachable by URL under `/media/` without a login or ownership check (Q-01). The API access check from S2 does not cover direct file URLs.
2. **L2:** an upload with a non-numeric `note` returns HTTP 500 instead of 400 or 404; this existed before S2 (F-06).

## Decision

Decided by the student on 2026-12-26 (D52): S2 attempt-01 is **accepted** with the known limitations L1 and L2; no attempt-02. The summary comment records the decision (`pr-summary/04-decision.md`). The student merges PR [#14](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/14) into `main` with a merge commit, which closes Issue [#13](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/13); S3 branches from the merged `main` (D34). No further attempt uses S2-REF v1, so it is released to `operator/released-references/slice-02/`.
