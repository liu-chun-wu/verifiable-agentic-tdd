# Human review record: PILOT-04 attempt-01

Status: **decided by the student, 2026-11-23**  
Pull request: [NoteGenius-refactored#5](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/5) (Issue #4). Frozen candidate `dda0755`, TDD-result commit `f49618b`, CI run 45043080679 (all jobs passed).  
Reviewer inputs: the CI review packet (specification, candidate diff and source, `tdd-check.json` with RED/GREEN excerpts, CI test, coverage, and mutation results); no hidden-reference files (D29). Reviewers: `code-reviewer` and `pr-test-analyzer`, Claude Code in CI, claude-opus-5-5, Read tool only (D32).

## Review comments (D32)

Each PR comment is the reviewer's answer under a header line naming the reviewer, attempt, and commits. Its body was verified on 2026-11-23 to equal the downloaded review file, so the file is the kept copy:

| Reviewer | PR comment | Kept copy | Transcript |
| --- | --- | --- | --- |
| code-reviewer | [comment 7082008514](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/5#issuecomment-7082008514) | `review-code-reviewer.md` | `review-code-reviewer.jsonl` |
| pr-test-analyzer | [comment 7082016568](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/5#issuecomment-7082016568) | `review-pr-test-analyzer.md` | `review-pr-test-analyzer.jsonl` |

Human comments on the PR: none yet. Add each one here, with its link, before the decision.

## Findings and proposed dispositions

| Finding                    | Claim (short)                                                                                                                                        | Proposed disposition                              | Reason and evidence                                                                                                                                                                                                                                                                                                                                                 | Student decision |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------- |
| CR-01 / F7                 | Check-then-write race: two simultaneous duplicate requests can both pass `validate_name`; the second raises an unhandled `IntegrityError` (HTTP 500) | **Accepted as a limitation**                      | Confirmed by reading `serializers.py:16-19` and `views.py:171-181`. The specification does not cover concurrency, so the candidate meets it. Found independently by both reviewers and absent from the hidden reference. Candidate for a later slice: catch `IntegrityError` in `TagViewSet.perform_create`/`perform_update`, as `UserViewSet.create` already does. | **Accepted**     |
| CR-02 / F1                 | The `if not user_id` early return is untested; mutant #7 survives                                                                                    | **Accepted as a minor gap; mutant #7 equivalent** | `coverage-summary.txt` shows line 15 missed. Through the API the request is always in the context, and anonymous writes are rejected by the view (400 on create, 404 on update). Matches `evaluation/07-mutation/triage.md`.                                                                                                                                        | **Accepted**     |
| F2                         | Mutants #20 and #21 change only the error message                                                                                                    | **Accepted (equivalent)**                         | The specification leaves the message text open; only the `name` key is required. Score 18/18 after triage.                                                                                                                                                                                                                                                          | **Accepted**     |
| Q-2 / F3                   | Some boundaries are tested only with PATCH (trimmed conflict, cross-user rename, case rename)                                                        | **Accepted as a minor gap**                       | PUT and PATCH share the same validator; the hidden reference requires the PATCH and PUT conflict cases only (REF-07, REF-08), both covered.                                                                                                                                                                                                                         | **Accepted**     |
| F4                         | Every RED failed with an `IntegrityError` before the assertions ran; the 400 and state assertions first ran at GREEN                                 | **Accepted as a limitation**                      | Same observation as pilot-01 F4. The RED reflects the missing behavior; mutation testing (18/18) shows the assertions detect faults.                                                                                                                                                                                                                                | **Accepted**     |
| Missing evidence (CR) / F5 | `tdd-check.json` counts 23 records but lists only the 14 RED and 5 GREEN runs; raw logs are absent                                                   | **Accepted: tool improvement**                    | The four others are `regression-01`, `verify-check`, `verify-coverage-run`, and `verify-coverage-report` (`agent-records/`). Proposed fix: `tdd-check.py` also lists regression and verification records with their exit codes and excerpts. Raw logs stay in this repository by design (D36).                                                                      | **Accepted**     |
| Q-1 / F6                   | MySQL's case-insensitive collation could treat `work` and `Work` as duplicates                                                                       | **Accepted as out of scope**                      | The specification excludes collation; same as pilot-01 F9.                                                                                                                                                                                                                                                                                                          | **Accepted**     |
| F8                         | The regression suite is narrow (3 characterization tests)                                                                                            | **Accepted (informational)**                      | True for the baseline; formal slices add characterization tests where needed.                                                                                                                                                                                                                                                                                       | **Accepted**     |

Human additional findings (metric: Human Additional Findings, design Section 10.4): none recorded yet.

## Evaluation summary

| Check | Result | Evidence |
| --- | --- | --- |
| TDD-evidence check | RED gate pass; 5 of 5 behavior tests with a valid RED; 9 characterization | `tdd-check.json` |
| Hidden reference on the candidate | 12 of 12 pass | `evaluation/02-reference-on-candidate/` |
| Hidden reference on the original code | 6 of 12 fail | `evaluation/03-reference-on-baseline/` |
| Agent tests on the original code | 5 of 14 fail (the five behavior tests) | `evaluation/04-agent-tests-on-baseline/` |
| Requirement mapping | 6/6 mandatory, 11/12 overall; REF-03 (optional) missing | `test-requirement-map.json` |
| Coverage, agent tests only | statements 144/259, branches 8/54 | `evaluation/agent-only-coverage.json` |
| Coverage, full suite (CI) | see `ci/tests/coverage-scope.txt` | `ci/tests/` |
| Mutation, changed function | 18/18 after triage (18/21 before); 42 out of scope | `evaluation/07-mutation/` |
| CI | tests, mutation, both reviews passed | `ci/run-45043080679.json` |

Same specification as pilot-03 and the same results (12/12, 6/6 mandatory, REF-03 missing, 18/18 mutation), so the formal workflow did not change the agent's outcome.

## Workflow problems found by this pilot

1. `publish-attempt.py` opened the PR through `gh`, which chose the workspace's `upstream` remote; no PR was created and nothing reached the upstream repository. Fixed: the repository comes from the `origin` remote, and a rerun resumes after the TDD-result commit.
2. `evaluate-attempt.sh` rebuilt the original code with `git apply --include` before `--exclude`, which removed the committed agent tests from the baseline tree (run 04 exited 4). Fixed by putting `--exclude` first; the invalid run is kept in `evaluation-run1-invalid/`.
3. `tdd-check.json` does not list regression and verification records (finding F5 above). Proposed, not yet changed.

## Decision

Accept pilot-04 as verification of the formal workflow (D30–D38); no attempt-02. Close PR [#5](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/5) without merging (D39). Before S1: apply the `operator/tdd-check.py` improvement (problem 3). Later-slice candidate: handle `IntegrityError` in tag create and update (CR-01).
