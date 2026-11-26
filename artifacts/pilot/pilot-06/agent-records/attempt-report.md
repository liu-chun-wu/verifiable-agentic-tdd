# Attempt report: PILOT-06 (specification PILOT-03 v1)

Agent: Claude Code (Claude Opus 5.5), single main-agent context, no subagents.
Branch: `slice-pilot-06-tag-duplicates`. The commit is local only and nothing was pushed.

## Changed files (commit `d5a8ebe`)

| File | Change |
| --- | --- |
| `backend/app01/serializers.py` | Added `TagSerializer.validate_name`. It rejects a name that the session user (`session['user_id']`) already owns, excluding the tag being updated, and returns `400 {"name": [...]}`. |
| `backend/app01/tests/agent/pilot_06/__init__.py` | New, empty. |
| `backend/app01/tests/agent/pilot_06/test_tag_duplicates.py` | New. 13 integration tests that use `APIClient`, a real session, and the real ORM on the SQLite test DB. |

Nothing else changed. No views, models, migrations, specification, tooling, or `.claude/` files were edited.

## Test IDs and cycle log

All 13 tests were written and RED-recorded before the first implementation change. None were written after implementation began, so there are no post-implementation tests.

| Test (`app01/tests/agent/pilot_06/test_tag_duplicates.py::`) | Req | Kind | RED record / classification | GREEN record |
| --- | --- | --- | --- | --- |
| `test_r1_create_duplicate_name_returns_400_and_creates_no_tag` | P3-R1 | behavior-development | R1-01-red / valid-behavioral-failure (IntegrityError → 500) | R1-01-green |
| `test_r1_create_duplicate_after_trimming_whitespace_returns_400` | P3-R1 (trim definition) | behavior-development | R1-02-red / valid-behavioral-failure | R1-02-green |
| `test_r2_put_rename_to_other_owned_name_returns_400_and_keeps_names` | P3-R2 | behavior-development | R2-01-red / valid-behavioral-failure | R2-01-green |
| `test_r2_patch_rename_to_other_owned_name_returns_400_and_keeps_names` | P3-R2 | behavior-development | R2-02-red / valid-behavioral-failure | R2-02-green |
| `test_r2_patch_rename_to_other_owned_name_after_trimming_returns_400` | P3-R2 (trim definition) | behavior-development | R2-03-red / valid-behavioral-failure | R2-03-green |
| `test_r3_create_unowned_name_returns_201_and_persists_for_session_user` | P3-R3 | characterization | R3-01-red / already-green | — |
| `test_r3_create_name_owned_only_by_other_user_returns_201` | P3-R3 (other-user definition) | characterization | R3-02-red / already-green | — |
| `test_r3_create_case_variant_of_owned_name_returns_201` | P3-R3 (case definition) | characterization | R3-03-red / already-green | — |
| `test_r3_put_with_own_current_name_returns_200` | P3-R3 | characterization | R3-04-red / already-green | — |
| `test_r3_patch_with_own_current_name_after_trimming_returns_200` | P3-R3 (trim definition) | characterization | R3-05-red / already-green | — |
| `test_r3_put_rename_to_unowned_name_returns_200_and_persists` | P3-R3 | characterization | R3-06-red / already-green | — |
| `test_r3_patch_rename_to_name_owned_only_by_other_user_returns_200` | P3-R3 (other-user definition) | characterization | R3-07-red / already-green | — |
| `test_r3_patch_rename_to_case_variant_of_other_owned_name_returns_200` | P3-R3 (case definition) | characterization | R3-08-red / already-green | — |

Before the change, every P3-R1 and P3-R2 RED reached the endpoint and failed the same way. The database's `unique_together ('name', 'user')` raised `django.db.utils.IntegrityError`, and Django logged "Internal Server Error". The response was never a 400 with a `name` key. Collection, imports, and DB setup all succeeded, so these are valid behavioral failures.

All P3-R3 tests passed at the RED gate because the behavior already existed. They are logged as characterization, and no implementation was written for P3-R3. They still matter after the change: they guard against the new validator rejecting too much. Examples are the self-exclusion when a tag keeps its own name, the per-user scoping, and case sensitivity.

Refactor was skipped. The change is one 8-line validator that follows the existing serializer style, and it has no duplication or naming problem to fix. No refactor record exists.

Full cycle log: `../.agent-evidence/pilot-06/tdd-log.jsonl` (13 entries, one per test).

## Command-record locations (relative to `backend/`)

- RED: `../.agent-evidence/pilot-06/R1-01-red`, `R1-02-red`, `R2-01-red`, `R2-02-red`, `R2-03-red`, `R3-01-red` … `R3-08-red`
- GREEN: `../.agent-evidence/pilot-06/R1-01-green`, `R1-02-green`, `R2-01-green`, `R2-02-green`, `R2-03-green`
- Regression: `../.agent-evidence/pilot-06/regression-01` (16 passed)
- Verification: `../.agent-evidence/pilot-06/verify-check`, `verify-coverage-run`, `verify-coverage-report`

Each record holds `command.json` (argv, exit code, timestamps, hashes), `output.log`, and the `before/` and `after/` source snapshots. Every RED record was taken while `app01/serializers.py` was still unmodified. No records were deleted or overwritten, and no retries were needed.

## Verification summary

```
VERIFICATION REPORT
==================

Build:     PASS (verify-check: "System check identified no issues (0 silenced).")
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     PASS (16/16 passed, 0 failed, 0 skipped; verify-coverage-run, regression-01)
Coverage:  (verify-coverage-report, branch mode; columns Stmts/Miss/Branch/BrPart/Cover)
           app01/serializers.py 52/10/12/0/75% -> statements 42/52; missing lines 52-61 are
             the pre-existing NoteSerializer.update (its branches are among the uncovered);
             all new validate_name lines are executed
           app01/views.py 148/84/40/4/37% -> statements 64/148
           TOTAL 307/117/56/4/56% -> statements 190/307
           Exact covered-branch counts are not printed by the report. No threshold applied;
           the human decides.
Security:  PASS (0 issues; only hit is the test-fixture password "secret123")
Diff:      1 file changed, 2 files added (commit d5a8ebe); working tree clean apart from
           sandbox placeholder dotfiles in the repository root

Overall:   READY for human review
Target:    NOT APPLICABLE (local-only attempt)

Issues to Fix:
(none blocking)
```

The only warning in every run is a third-party `FutureWarning` from `google.api_core` about Python 3.11 support. It is unrelated to this change.

## Remaining limitations

- The validator checks first and the insert happens afterwards. Two concurrent requests could both pass validation, and the losing request would still hit the DB `unique_together` constraint and get a 500. The spec doesn't cover concurrency, and this was not tested.
- If a `TagSerializer` is used without a request in its context, the validator compares against `user_id=None` and never reports a duplicate. The tag viewset always provides the request, so this path isn't reachable through the API and isn't tested. Coverage.py doesn't count the inline conditional as a branch.
- The error message (`此標籤名稱已存在。`) follows the codebase's existing Chinese messages. The spec leaves the text open.
- Behavior was verified on SQLite only. MySQL collation and case-insensitive duplicates are out of scope.
- An anonymous POST still behaves as before (`perform_create` raises "使用者未登入"). Ownership and authorization are out of scope and were not tested.

## Unresolved questions

None blocked the attempt. One question for the specification owner: should a concurrent-duplicate race also map to 400 (for example, by catching `IntegrityError` in `perform_create`/`perform_update`)? That would be a new requirement.
