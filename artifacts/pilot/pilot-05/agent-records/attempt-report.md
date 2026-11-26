# Attempt report: PILOT-05 (specification PILOT-03 v1, reject duplicate tag names)

Agent: Claude Code (Claude Opus 5.5), single main-agent context, no subagents.
Branch: `slice-pilot-05-tag-duplicates` (local only; nothing pushed).
Commit: `b480c0d feat(tags): reject duplicate tag names per session user on create and update`.

## Changed files (committed)

| File | Change |
| --- | --- |
| `backend/app01/serializers.py` | Added `TagSerializer.validate_name` (+10 lines). It rejects a name the session user (`session['user_id']`) already owns, excluding the tag being updated. The serializer raises `serializers.ValidationError`, so the API returns HTTP 400 `{"name": [...]}` before any save. |
| `backend/app01/tests/agent/pilot_05/__init__.py` | New, empty. |
| `backend/app01/tests/agent/pilot_05/test_tag_duplicates.py` | New, 13 integration tests. |

No model, migration, view, URL, or existing test changed.

## Approach

- The duplicate check runs in field validation, after DRF `CharField` trimming. That makes "duplicate" mean "equal after the existing input handling (trim)". The comparison is an exact ORM `name=value` filter, which is case-sensitive on SQLite.
- Only tags with `user_id == session['user_id']` count, so another user's tag never conflicts.
- On update, `self.instance` is excluded, so keeping a tag's own current name still works.
- Before the change, duplicates reached the DB `unique_together` constraint and raised an unhandled `IntegrityError` (HTTP 500).

## Test IDs and cycle log

All tests are in `app01/tests/agent/pilot_05/test_tag_duplicates.py`. All 13 were written and RED-recorded before the first implementation change. No post-implementation tests.

| # | Test | Req | Kind | RED record | RED classification | GREEN record |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `test_r1_create_exact_duplicate_returns_400_with_name_key_and_creates_nothing` | P3-R1 | behavior-development | R1-01-red | valid-behavioral-failure (IntegrityError → 500) | R1-01-green |
| 2 | `test_r1_create_duplicate_after_trimming_whitespace_returns_400_and_creates_nothing` | P3-R1 (trim def.) | behavior-development | R1-02-red | valid-behavioral-failure | R1-02-green |
| 3 | `test_r2_put_rename_to_other_owned_name_returns_400_and_both_names_kept` | P3-R2 | behavior-development | R2-01-red | valid-behavioral-failure | R2-01-green |
| 4 | `test_r2_patch_rename_to_other_owned_name_returns_400_and_both_names_kept` | P3-R2 | behavior-development | R2-02-red | valid-behavioral-failure | R2-02-green |
| 5 | `test_r2_patch_rename_to_other_owned_name_after_trimming_returns_400_and_both_names_kept` | P3-R2 (trim def.) | behavior-development | R2-03-red | valid-behavioral-failure | R2-03-green |
| 6 | `test_r3_create_new_name_returns_201_and_persists_tag_for_session_user` | P3-R3 | characterization | R3-01-red | already-green | n/a |
| 7 | `test_r3_create_name_owned_only_by_other_user_returns_201` | P3-R3 (other-user def.) | characterization | R3-02-red | already-green | n/a |
| 8 | `test_r3_create_case_variant_of_owned_name_returns_201` | P3-R3 (case def.) | characterization | R3-03-red | already-green | n/a |
| 9 | `test_r3_put_with_own_current_name_returns_200_and_keeps_name` | P3-R3 | characterization | R3-04-red | already-green | n/a |
| 10 | `test_r3_patch_with_own_current_name_after_trimming_returns_200_and_keeps_name` | P3-R3 (trim def.) | characterization | R3-05-red | already-green | n/a |
| 11 | `test_r3_put_rename_to_unowned_name_returns_200_and_persists_rename` | P3-R3 | characterization | R3-06-red | already-green | n/a |
| 12 | `test_r3_patch_rename_to_name_owned_only_by_other_user_returns_200` | P3-R3 (other-user def.) | characterization | R3-07-red | already-green | n/a |
| 13 | `test_r3_patch_rename_to_case_variant_of_other_owned_name_returns_200` | P3-R3 (case def.) | characterization | R3-08-red | already-green | n/a |

- **P3-R1 and P3-R2:** every RED failed for the right reason. The API raised `django.db.utils.IntegrityError: UNIQUE constraint failed: tags.name, tags.user_id` from `TagViewSet.perform_create` / `perform_update`, giving Internal Server Error instead of 400. There were no import, syntax, or DB-setup errors.
- **P3-R3:** all 8 tests passed at the RED gate. I reviewed each one as adequate: the inputs match the stated partitions, and each checks status plus persisted state. The behavior already existed, so I classified them as characterization, and none of them drove an implementation change. They remain as guards against over-implementation: case-insensitive checks, cross-user checks, and failing to exclude the tag itself on update.
- **Refactor:** skipped. The change is one small validator with no duplication, so no `*-refactor` record and no second commit.
- **Regression:** `regression-01`, 16 passed.

Full cycle log: `.agent-evidence/pilot-05/tdd-log.jsonl` (13 lines, one per test).

## Command-record locations

All are under `.agent-evidence/pilot-05/` (relative to the repo root). Each holds `command.json`, `output.log`, `before/`, and `after/`.

- RED: `R1-01-red`, `R1-02-red`, `R2-01-red`, `R2-02-red`, `R2-03-red`, `R3-01-red` … `R3-08-red`
- GREEN: `R1-01-green`, `R1-02-green`, `R2-01-green`, `R2-02-green`, `R2-03-green`
- Regression: `regression-01`
- Verification: `verify-check`, `verify-coverage-run`, `verify-coverage-report`

There were no retries and no invalid REDs. All RED records were taken before `app01/serializers.py` was edited.

## Verification summary

```
VERIFICATION REPORT
==================

Build:     PASS (verify-check: "System check identified no issues (0 silenced).")
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     PASS (16/16 passed, 0 skipped; verify-coverage-run; also regression-01)
Coverage:  app01/serializers.py: statements 41/51 covered, 12 branches, 0 partial, 75%
           (missing lines 52-61 = NoteSerializer.update, untouched). No line or partial branch
           of the new validate_name is reported (its lines and both `if` branches are exercised:
           create vs update, duplicate vs not).
           TOTAL: 306 statements, 117 missed; 56 branches, 4 partial; 56% (verify-coverage-report)
           (BrPart = partially covered branches; the report doesn't print a fully-missed branch count.)
Security:  PASS (0 issues; only hit is password="secret123" in the test fixture helper; no print()/secrets)
Diff:      1 file changed (serializers.py), 2 files added (tests)

Overall:   READY for human review
Target:    NOT APPLICABLE (local-only attempt)
```

Warnings: one third-party `FutureWarning` from google.api_core about Python 3.11 support. It is unrelated to this change.

## Remaining limitations

- **Race condition.** The check is application-level: check, then save. Two concurrent requests could both pass validation. The DB `unique_together` constraint then still raises `IntegrityError` (500) for the loser. I didn't add an `IntegrityError`-to-400 fallback because no test could drive it at the RED gate.
- **MySQL collation.** The case-sensitivity tests run on SQLite only. On a case-insensitive MySQL collation, the DB constraint would treat `Work`/`work` as duplicates. The specification puts this out of scope.
- **Unauthenticated requests.** With no `session['user_id']`, the validator filters `user_id=None` and finds nothing. The existing `perform_create` then rejects the request as before. No test covers this, since authorization is out of scope.
- **Error message.** The message is English ("You already have a tag with this name."), while other messages in the codebase are Chinese. The specification leaves the message text unspecified.
- **Commit message.** It follows the command-sheet form plus the required `Co-Authored-By` trailer line.

## Blocked / environment notes

- Early on, one exploratory compound shell command (`ls … | head … && cat … && ls …`) was denied by the session's permission rules. I switched to the command-sheet forms and the Read tool. No evidence or implementation step was affected.

## Unresolved questions

1. Should concurrent duplicate writes, which currently fall through to the DB constraint and return 500, also map to 400 `{"name": …}`? That would need a specification decision and a test strategy for the race.
2. Should the duplicate error message be localized to match the codebase's Chinese messages?
