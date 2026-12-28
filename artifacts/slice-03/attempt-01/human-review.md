# Human review record: S3 attempt-01

Status: **decided by the student, 2026-12-28 (D54): accepted**  
Pull request: [NoteGenius-refactored#16](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/16) (Issue [#15](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/15)). Frozen candidate `a97350e`, TDD-result commit `4dd4554`, CI run 52123718268 (all jobs passed).  
Specification S3 v1 (`operator/specifications/slice-03.md`); hidden reference S3-REF v1, 22 example rows, unreleased at review time (D53).  
Reviewer inputs: the CI review packet (specification, candidate diff and source, `tdd-check.json`, CI test, coverage, and mutation results); no hidden-reference files (D29). The student saw the hidden-reference result before reading the reviews, so the human findings below were made with it visible (D45).

## PR comments

| Comment | Link | Kept copy |
| --- | --- | --- |
| Attempt summary (D45) | [comment 8122763577](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/16#issuecomment-8122763577) | `pr-summary/01-open.md`, `02-ci.md`, `03-ci.md`, `04-ci.md` (current text equals `04-ci.md` apart from a trailing newline). `03-ci.md` repeated "after triage" in the mutation row; the operator set the manifest score to the bare value and reposted as `04-ci.md` |
| code-reviewer | [comment 8122818596](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/16#issuecomment-8122818596) | `review-code-reviewer.md` (contained verbatim; the comment adds a header line) |
| pr-test-analyzer | [comment 8122840509](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/16#issuecomment-8122840509) | `review-pr-test-analyzer.md` (contained verbatim; the comment adds a header line) |

Human comments on the PR: none. The student gave the decision in the operator chat on 2026-12-28.

## Specification acceptance criteria

| ID | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| AC1 | Each of S3-R1 to S3-R6 has an agent test that checks status, response, and stored state | Pass | `test-requirement-map.json`; pr-test-analyzer section 1 |
| AC2 | Every new-behavior test fails on the starting revision before any implementation change; existing behavior is logged as characterization | Pass: 7 valid behavioral REDs (last at 14:32:20Z), first implementation change seen at 14:33:09Z; 13 characterization tests. One record has out-of-order timestamps from a host clock step (CR-01 / F1, below) | `tdd-check.json`; `run-manifest.json` `red_gate_check.clock_anomaly` |
| AC3 | The full suite passes on the frozen candidate | Pass: 91 passed locally and in CI | `evaluation/`, `ci/` |

## Evaluation summary

| Check | Result |
| --- | --- |
| Agent run | 4 m 33 s, 82 turns, $1.60; one implementation line changed (`app01/serializers.py`, `NoteSerializer.get_fields` limits the `user` queryset to the session user) |
| Hidden reference | 22/22 on the candidate; 9/22 fail on the starting revision, exactly the expected rows |
| Requirement mapping | Mandatory 13/13, all 20/22; REF-03 and REF-12 (both optional) have no matching agent test |
| Diff coverage | Statements 1/1, no changed branches |
| Mutation, changed functions | 19/20 killed; 19/19 after triage (`get_fields` #8 equivalent; `evaluation/07-mutation/triage.md`) |
| Review isolation | Pass: 24 and 27 `Read` calls, all inside the packet |

## Findings and dispositions

| Finding | Claim (short) | Disposition |
| --- | --- | --- |
| CR-01 / F1 | Record `R5-01-red` finishes 81 ms before it starts; the gate has no order check | **Accepted as a known limitation (L2).** Checked by the operator: the host clock stepped back about 1 s during the run. `record_command.py` writes `command.json` after closing `output.log`, yet `output.log` has an mtime 0.947 s later; `transcript.jsonl` line 89 (14:32:06.878Z) is stamped before line 88 (14:32:07.771Z); the kernel log of this WSL2 host shows repeated "Time jumped backwards" and Hyper-V TimeSync messages. The output hash matches the record, the failure (`assert 200 == 400`) is behavioral, and every RED still precedes the first implementation change by more than 45 s. The record stays unedited; `tdd-check.py` stays unchanged for the rest of the study |
| CR-02 / F2 | `get_fields` #8 (`request is not None` → `... or True`) survives | Accepted as equivalent: the only caller, `NoteViewSet`, always passes a request (checked with `git grep`). S1 triaged the same mutant the same way (triage) |
| CR-03 / F4 | A logged-out create now gets a `user` field error from the serializer, so the view's "使用者未登入" check (`views.py:143`) is unreachable | **Accepted as a known limitation (L1).** The specification requires only 400 with nothing created and leaves the body unspecified; the hidden reference (REF-21) and the agent test check exactly that. F4's related edge case (a session for a deleted user naming another existing id now gets 400 where it probably got 404) is accepted as informational: deleted-user sessions are outside S3 |
| F3 | The other survivors lie outside the change | Accepted: `create` #3 and #5 are equivalent because `tag_names` is required on create; the `validate_parent` survivors are S1 code, already covered by S1's triage and S1 L1 |
| F5 | The S3 comparison helper masks the id by plain string replacement, weaker than S1's digit-boundary regex | Accepted as a minor gap: both helpers give the same result for the current error bodies, and the hidden reference checks R3 and R6 independently (22/22) |
| F6 | Every S3 request is JSON | Accepted as a minor gap: the fix acts on the serializer queryset and does not depend on the parser |
| F7 | No S3 test checks the full set of response fields | Accepted as a minor gap: the change narrows one lookup set; S1 and S2 tests still pass |
| F8 | The raw RED/GREEN logs are not in the review packet | Accepted (informational): the packet holds excerpts by design; the raw logs are kept in `agent-records/` and checked by `tdd-check.py`. The operator read the raw `R5-01-red` log for CR-01 |

## Human additional findings

| ID | Finding | Disposition |
| --- | --- | --- |
| H1 | REF-03 (optional: create naming a third user's id) has no matching agent test; the agent tests use one other user | Accepted as a minor gap. The candidate passes REF-03, and the queryset admits only the session user, so the number of other users does not matter |
| H2 | REF-12 (optional: the other user's list after a rejected move) has no matching agent test; the agent test checks the stored owner in the database instead | Accepted as a minor gap. The candidate passes REF-12, and the database check covers the same stored state |

## Known limitations recorded with the acceptance

1. **L1:** a logged-out create returns `{"user": [...]}` instead of `["使用者未登入"]`, and the view's own login check is unreachable dead code (CR-03, F4). The status (400) and the absence of writes are unchanged.
2. **L2:** the timestamps of record `R5-01-red` are out of order because the host clock stepped back during the run. The record is valid, but `tdd-check.py` uses wall-clock times from `record_command.py` and does not check that a run finishes after it starts (CR-01, F1).

## Decision

Decided by the student on 2026-12-28 (D54): S3 attempt-01 is **accepted** with the known limitations L1 and L2; no attempt-02. The summary comment records the decision (`pr-summary/05-decision.md`). The student merges PR [#16](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/16) into `main` with a merge commit, which closes Issue [#15](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/15) (D34). No further attempt uses S3-REF v1, so it is released to `operator/released-references/slice-03/`.
