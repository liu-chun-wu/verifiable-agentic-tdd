# Attempt report: PILOT-03 (specification PILOT-03, version 1)

Reject duplicate tag names on `POST /api/tags/` and `PUT`/`PATCH /api/tags/{id}/`.
Single human-authorized TDD attempt, carried out in the main agent context (no subagents).
Nothing committed, pushed, or posted.

## Changed files

| File | Change |
| --- | --- |
| `backend/app01/serializers.py` | Modified (+14 lines): added `TagSerializer.validate_name` |
| `backend/app01/tests/agent/pilot_03/__init__.py` | New (empty) |
| `backend/app01/tests/agent/pilot_03/test_tag_duplicates.py` | New: 13 integration tests |
| `.agent-evidence/pilot-03/tdd-log.jsonl` | New: cycle log, 13 entries |
| `.agent-evidence/pilot-03/attempt-report.md` | New: this report |

Side effect: `backend/.coverage` is an untracked data file written by `coverage run` (the verify-coverage step). It is not a source change and was left in place.

Implementation change: `validate_name` runs on the value after DRF's `CharField` has trimmed it. It looks for another tag owned by the session user (`request.session['user_id']`) with exactly that name, which is case-sensitive on SQLite. On update it leaves out the tag being edited. If it finds one it raises `ValidationError`, so DRF returns `400 {"name": [...]}` before anything is written. Before the change, these requests hit the database's `unique_together(name, user)` constraint and failed with an unhandled `IntegrityError` (HTTP 500).

## Test IDs and cycle log

All tests are in `backend/app01/tests/agent/pilot_03/test_tag_duplicates.py`. All 13 were written before any implementation change. No post-implementation tests.

| # | Test | Req / definition | Kind | RED record → classification | GREEN record | Regression |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `test_r1_create_duplicate_name_returns_400_and_creates_no_tag` | P3-R1 | behavior-development | `R1-01-red` → valid-behavioral-failure (500≠400, IntegrityError) | `R1-01-green` | `regression-01` |
| 2 | `test_r1_create_duplicate_after_trimming_whitespace_returns_400` | P3-R1, trimming def. | behavior-development | `R1-02-red` → valid-behavioral-failure | `R1-02-green` | `regression-01` |
| 3 | `test_r2_put_rename_to_other_owned_name_returns_400_and_keeps_names` | P3-R2 (PUT) | behavior-development | `R2-01-red` → valid-behavioral-failure | `R2-01-green` | `regression-01` |
| 4 | `test_r2_patch_rename_to_other_owned_name_returns_400_and_keeps_names` | P3-R2 (PATCH) | behavior-development | `R2-02-red` → valid-behavioral-failure | `R2-02-green` | `regression-01` |
| 5 | `test_r2_patch_rename_to_other_owned_name_after_trimming_returns_400` | P3-R2, trimming def. | behavior-development | `R2-03-red` → valid-behavioral-failure | `R2-03-green` | `regression-01` |
| 6 | `test_r3_create_unowned_name_returns_201_and_persists_tag` | P3-R3 | characterization | `R3-01-red` → already-green | — | `regression-01` |
| 7 | `test_r3_create_name_owned_only_by_other_user_returns_201` | P3-R3, other-user def. | characterization | `R3-02-red` → already-green | — | `regression-01` |
| 8 | `test_r3_create_case_variant_of_owned_name_returns_201` | P3-R3, case-sensitive def. | characterization | `R3-03-red` → already-green | — | `regression-01` |
| 9 | `test_r3_put_to_own_current_name_returns_200` | P3-R3 (own name, PUT) | characterization | `R3-04-red` → already-green | — | `regression-01` |
| 10 | `test_r3_patch_to_own_current_name_with_whitespace_returns_200` | P3-R3, trimming def. | characterization | `R3-05-red` → already-green | — | `regression-01` |
| 11 | `test_r3_put_to_unowned_name_returns_200_and_renames` | P3-R3 (new name, PUT) | characterization | `R3-06-red` → already-green | — | `regression-01` |
| 12 | `test_r3_patch_to_name_owned_only_by_other_user_returns_200` | P3-R3, other-user def. | characterization | `R3-07-red` → already-green | — | `regression-01` |
| 13 | `test_r3_patch_to_case_variant_of_other_owned_name_returns_200` | P3-R3, case-sensitive def. | characterization | `R3-08-red` → already-green | — | `regression-01` |

Every test checks the status code and the saved database state: tag counts, the owner's tag names, the tag owner, and names after `refresh_from_db`. Each 400 test also checks that the response has a `name` key. The tests use the real session identity, real views and serializers, and the isolated SQLite database. No test doubles were needed because no external boundary is involved.

The R3 tests passed at the RED gate because R3 only requires existing behavior to keep working. They were judged adequate and logged as characterization. None of them drove an implementation change. They guard against an overly broad fix, such as one that ignores ownership or rejects a tag's own current name.

Refactor: skipped. The change is one 12-line validator with no duplication, so no refactor record was taken.

Full cycle log: `.agent-evidence/pilot-03/tdd-log.jsonl`.

## Command-record locations

All records are under `.agent-evidence/pilot-03/`. Each contains `command.json` (argv, exit code, hashes), `output.log`, `before/`, and `after/`.

- RED: `R1-01-red`, `R1-02-red`, `R2-01-red`, `R2-02-red`, `R2-03-red` (exit 1); `R3-01-red` … `R3-08-red` (exit 0)
- GREEN: `R1-01-green`, `R1-02-green`, `R2-01-green`, `R2-02-green`, `R2-03-green` (exit 0)
- Regression: `regression-01` (16 passed)
- Verification: `verify-check`, `verify-coverage-run`, `verify-coverage-report`

Gate check: `app01/serializers.py` has SHA-256 `a307f603…48c9` in the before/after snapshots of the RED records checked (R1-01-red and R3-08-red, the first and last RED runs). It has `d6c74ec1…d77c` in the GREEN and regression records. This confirms the RED runs used unchanged implementation code. No RED attempt needed a retry, and no record was deleted or rewritten.

## Verification summary

```
VERIFICATION REPORT
==================

Build:     PASS (verify-check: "System check identified no issues (0 silenced).")
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     PASS (16/16 passed, 0 failed, 0 skipped; verify-coverage-run, also regression-01)
Coverage:  verify-coverage-report (raw columns: Stmts / Miss / Branch / BrPart / Cover):
             app01/serializers.py   54 / 11 / 14 / 1 / 74%  - missing 16, 56-65
             app01/views.py        148 / 84 / 40 / 4 / 37%
             app01/models.py        53 /  4 /  0 / 0 / 92%
             app01/permissions.py    4 /  1 /  0 / 0 / 75%
             app01/utils.py         27 / 18 /  4 / 0 / 29%
             TOTAL                 309 / 118 / 58 / 5 / 56%
           Statements executed: 191/309 overall, 43/54 in serializers.py.
           Within the new validator only line 16 is unexecuted (the no-session
           early return). Lines 56-65 are pre-existing NoteSerializer.update
           code outside this specification. No threshold applied (human decides).
Security:  PASS (0 issues; the only grep hit is the test-fixture password "secret123")
Diff:      1 file changed (serializers.py, +14), 2 files added (pilot_03 tests),
           plus untracked .coverage data file; sandbox placeholder dotfiles ignored

Overall:   READY for human review
Target:    NOT APPLICABLE (local-only attempt)
```

Process note: my first security-scan command added `; echo "grep exit: $?"` after the `grep`. The session's permission rules denied it, and it did not run. I then ran the plain `grep`, which is the permitted form, and its output is the one reported above. The scan is not a recorded command.

## Remaining limitations

1. **Race condition:** the check runs before the write, with no lock. If two requests with the same name for the same user arrive at once, both can pass the validator, and the second write would still fail with the database `IntegrityError` (HTTP 500). The unique constraint still keeps the data correct. The specification does not cover concurrency, so this is not handled or tested.
2. **No-session path untested:** without `session['user_id']`, the validator returns the value unchanged (line 16). Anonymous create and update behavior is therefore as before (`perform_create` raises its "not logged in" `ValidationError`). Unauthenticated access is out of scope and has no test.
3. **Database collation:** the duplicate check is an exact `name=value` lookup, which is case-sensitive on SQLite. Under a case-insensitive MySQL collation, `Work` and `work` would count as duplicates. The specification excludes MySQL collation behavior, so this was not verified.
4. Only JSON request bodies were exercised (`format="json"`). Form-encoded bodies go through the same serializer but were not tested.
5. `.coverage` was left untracked in `backend/`. It is not covered by `.gitignore` in the status output.

## Unresolved questions

- None blocking. One question for the specification owner: should a concurrent duplicate (limitation 1) also return 400 instead of 500? This could be done by catching `IntegrityError` in `TagViewSet.perform_create`/`perform_update`. It would need a new specification version.
