# Human review record: PILOT-05 attempt-01

Status: **decided by the student, 2026-11-26 (D44)**  
Pull request: [NoteGenius-refactored#7](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/7) (Issue [#6](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/6)). Frozen candidate `b480c0d`, TDD-result commit `36d40a9`, CI run 45639726618 (all jobs passed).  
Purpose (D43): verify the D41 additions, Hypothesis properties in the hidden reference and diff coverage, with the T1-T6 tools in a full formal-workflow run before a formal slice depends on them. Specification PILOT-03 v1, unchanged from pilot-03 and pilot-04.  
Reviewer inputs: the CI review packet (specification, candidate diff and source, `tdd-check.json` with RED/GREEN excerpts, CI test, coverage, and mutation results); no hidden-reference files (D29). Reviewers: `code-reviewer` and `pr-test-analyzer`, Claude Code in CI (D32).

## Review comments (D32)

Each PR comment is the reviewer's answer under a header line naming the reviewer, attempt, and commits. Its body was verified on 2026-11-25 to equal the downloaded review file, so the file is the kept copy:

| Reviewer | PR comment | Kept copy | Transcript |
| --- | --- | --- | --- |
| code-reviewer | [comment 7166130782](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/7#issuecomment-7166130782) | `review-code-reviewer.md` | `review-code-reviewer.jsonl` |
| pr-test-analyzer | [comment 7166152366](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/7#issuecomment-7166152366) | `review-pr-test-analyzer.md` | `review-pr-test-analyzer.jsonl` |

Human comments on the PR: none yet. Add each one here, with its link, before the decision.

## Findings and proposed dispositions

| Finding | Claim (short) | Proposed disposition | Reason and evidence |
| --- | --- | --- | --- |
| Q-01 / F5 | Check-then-write race: two simultaneous duplicate requests can both pass `validate_name`; the second gets an unhandled `IntegrityError` (HTTP 500) | **Accepted as a limitation** | Same as pilot-04 CR-01. The specification does not address concurrency, and the database constraint prevents bad data. Properties send one request at a time, so they cannot detect it either. Later-slice candidate, as recorded in D40 |
| N-01 / F2 | No agent test for a trimmed conflict with `PUT` or a `PUT` rename to another user's name; only `PATCH` has them | **Accepted as a minor gap** | PUT and PATCH share the field trimming and `validate_name`. The hidden reference covers both: PROP-03 draws `put` or `patch` with padded names, and it holds on the candidate |
| N-02 | Full RED/GREEN logs are not in the review packet | **Accepted (by design)** | D36 sends excerpts; raw logs stay in this repository (`agent-records/`), and `tdd-check.json` verifies each against its recorded hash |
| F1 | Mutants #15-#18 change only the message text | **Accepted (equivalent)** | The specification leaves the message unspecified; `evaluation/07-mutation/triage.md`. Score 14/14 after triage |
| F3 | Every RED failed on the unhandled `IntegrityError` before the assertions ran | **Accepted as a limitation** | Same observation as pilot-04 F4: the 400-vs-500 behavior is what these tests newly prove; the state assertions guard against regressions |
| F4 | `validate_name` reads `self.context['request']` without a fallback, so a write without a request in the context would raise `KeyError` | **Accepted (informational)** | The only write path is `TagViewSet`, which supplies the request; `NoteSerializer` nests `TagSerializer` read-only. Pilot-04 had a guard here, which was its one uncovered changed line; this candidate has none, so its diff coverage is 8/8 |
| F6 | MySQL's case-insensitive collation could treat `Work` and `work` as duplicates | **Accepted as out of scope** | The specification excludes MySQL collation (same as pilot-04 Q-1) |
| F7 | The anonymous create path and the ownership branch on update (`views.py:174`, `180`) are untested | **Accepted as out of scope** | Authorization is excluded by the specification; S2 and S3 cover ownership |

Human additional findings (metric: Human Additional Findings, design Section 10.4): none recorded yet.

Question for the student: `test-requirement-map.json` counts REF-12 (optional; `PATCH` rename to a new distinct name) as covered by the agent's `PUT` test for a new distinct name plus its `PATCH` test for a name only another user owns. Confirm this, or mark REF-12 missing (optional 4/6, overall 10/12).

## Evaluation summary

| Check | Result | Evidence |
| --- | --- | --- |
| TDD-evidence check | RED gate pass; 5 of 5 behavior tests with a valid RED; 8 characterization | `tdd-check.json` |
| Hidden reference examples on the candidate | 12 of 12 pass | `evaluation/reference-summary.json` (records private) |
| Hidden reference examples on the original code | 6 of 12 fail | same |
| **Hidden reference properties on the candidate** | **3 of 3 hold**, 50 generated inputs each | same, `properties` section |
| **Hidden reference properties on the original code** | **3 of 3 fail**, each with a shrunk counterexample; repeat run identical | same; counterexamples private |
| Agent tests on the original code | 5 of 13 fail (the five behavior tests) | `evaluation/04-agent-tests-on-baseline/` |
| Requirement mapping | 6/6 mandatory, 11/12 overall; REF-03 (optional) missing | `test-requirement-map.json` |
| Coverage, agent tests only | statements 142/256, branches 7/52 (fixed scope) | `evaluation/agent-only-coverage.json` |
| **Diff coverage, agent tests only** | **statements 8/8, branches 4/4**; nothing to triage | `evaluation/diff-coverage.json` |
| Coverage, full suite (CI) | see `ci/tests/coverage-summary.txt` | `ci/tests/` |
| Mutation, changed function (agent tests) | 14/14 after triage (14/18 before); 42 out of scope | `evaluation/07-mutation/` |
| **Reference mutation check (T6)** | examples kill #1-#14; properties kill #1-#14; both leave the four message-text mutants | `evaluation/07-mutation/triage.md`; records private |
| CI | tests, mutation, both reviews passed | `ci/run-45639726618.json` |

Shrunk counterexamples on the original code (each an HTTP 500 from the `unique_together` constraint): create `'0'` twice (PROP-01); user B re-creates its own `'0'` (PROP-02); `PUT` renames `'00'` to `'0'` (PROP-03).

### Comparison with pilot-04 (same specification and workflow)

| Measure | pilot-04 | pilot-05 |
| --- | --- | --- |
| Agent run | 4 m 51 s, 74 turns, $1.42 | 4 m 2 s, 65 turns, $1.42 |
| Valid RED / characterization | 5 / 9 | 5 / 8 |
| Hidden reference examples | 12/12 | 12/12 |
| Requirement mapping | 6/6, 11/12 | 6/6, 11/12 |
| Diff coverage | 10/11 statements, 5/6 branches (untested early-return guard) | 8/8, 4/4 |
| Mutation after triage | 18/18 | 14/14 |

### Value of the properties

On this specification the properties add breadth, and they add no extra fault detection: they hold on the candidate, fail on the original code with minimal counterexamples, and kill the same mutants as the example reference. The example reference was already strong for a one-rule specification. The properties also cover partitions the agent's tests left out (N-01: `PUT` with trimming and cross-user `PUT`) through generated inputs. The expected benefit is larger for rules with more input combinations, such as S2 ownership (D41).

## Acceptance criteria (D43)

| ID | Criterion | Result |
| --- | --- | --- |
| A1 | S1 path unchanged | Pass: without `--properties`, a rerun on pilot-04's candidate reproduced runs 01-05, coverage totals, and the reference summary exactly (2026-11-25, scratch copy, deleted) |
| A2 | Workflow end to end | Pass: RED gate pass, CI passed, both reviews posted, `config_matches_installed: true` |
| A3 | Properties on the candidate | Pass: 3 of 3 hold; nothing to triage |
| A4 | Properties fail on the original code with counterexamples | Pass: all three fail. The plan expected PROP-02 to pass; it fails because it also covers the second user's own duplicates (P3-R1) |
| A5 | Repeat run identical | Pass: `repeat_identical: true`; counterexamples equal |
| A6 | Agent environment unchanged | Pass: agent lock, `requirements-test.in`, and installed packages hash-identical before and after; configuration hashes match pilot-04 |
| A7 | Diff coverage from the script, uncovered lines triaged | Pass: 8/8 and 4/4; nothing uncovered |
| A8a | Pilots 01-04 unchanged on the dashboard | Pass: `/api/state` differs only by the new `coverage.diff: null`; pages and overview lines unchanged |
| A8b | Hidden-answer panel splits examples and properties, without counterexample content | Pass |
| A8c | Coverage panel shows diff coverage | Pass |
| A8d | Overview line shows both items for pilot-05 only | Pass |
| A9 | Each property run under 5 minutes | Pass: 2.5-4.1 s |
| A10 | Kill sets recorded and compared | Pass: identical for agent tests, examples, and properties |
| A11 | Retention | Pass: no copied evidence (the example reference used in place), no `.hypothesis/` folders, empty `stderr.txt` deleted, private records git-ignored |

## Workflow problems found by this pilot

1. Dry run before the freeze: the Hypothesis "explain" phase and Django's error log made a failing property log 57,000 lines. Fixed: explain phase off in the reference settings and `--show-capture=no` on property runs; the logs are now under 200 lines.
2. Dry run: Hypothesis 6.170 prints "Failing test case:" and "Draw N" lines, and long test names have single-underscore headers. Fixed in the counterexample parser of `evaluate-attempt.sh`.
3. Dry run: mutmut reruns tests in one process, which trips Hypothesis's `differing_executors` health check. Fixed: suppressed in the reference settings (`database=None`, so nothing is replayed).
4. Dashboard overview: while a reference is unreleased its run records are private, so the overview line showed no reference count for pilot-05. Fixed: it falls back to the summary counts the panel uses.
5. Not fixed (pre-existing): at phone width the attempt page is wider than the screen because of the wide TDD-evidence table; the committed dashboard behaves the same.

## Proposed decision (for the student)

Accept pilot-05 as verification of the D41 additions and the T1-T6 tools; no attempt-02. Close PR [#7](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/7) and Issue [#6](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/6) without merging, so `main` stays the baseline for S1. Then release the property reference (`operator/references/pilot-05/` to `operator/released-references/pilot-05/` with `RELEASE.md`, D20 rule), move its private records into `evaluation/`, and fold the final commands into the guide (D3, G1, G1b, G2, H, M) and D41.

## Decision

Decided by the student on 2026-11-26 (D44): pilot-05 is accepted as verification of the D41 additions and the T1-T6 tools; no attempt-02. PR [#7](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/7) and Issue [#6](https://github.com/liu-chun-wu/NoteGenius-refactored/issues/6) are closed without merging, so `main` stays the baseline for S1. Review dispositions stay the proposals above (pilots need none, D23), and the REF-12 mapping stays as counted by the operator. The property reference stays unreleased until pilot-06, which reuses it, has finished.

Before closing, the D45 tools were tried on PR #7 (D45 plan, R2): `operator/check-review-isolation.py` passed for both reviewers (`review-isolation.json`), and `operator/post-attempt-summary.py` posted the attempt-summary comment and edited it in place with the decision ([comment 7186012298](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/7#issuecomment-7186012298); kept versions in `pr-summary/`). Pilot-05 itself ran in the D33 order.
