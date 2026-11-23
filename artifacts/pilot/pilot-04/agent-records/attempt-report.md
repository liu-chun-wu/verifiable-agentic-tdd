# Attempt report: PILOT-04 (specification PILOT-03 v1, duplicate tag names)

Agent: Claude Code (Claude Opus 5.5), single main-agent context, no subagents.
Branch: `slice-pilot-04-tag-duplicates` (local only; not pushed).
Skills invoked: `tdd-workflow` (before the first test), `verification-loop` (before this report).

## Changed files (commit `dda0755`)

| File | Change |
| --- | --- |
| `backend/app01/serializers.py` | Added `TagSerializer.validate_name` (+13 lines) |
| `backend/app01/tests/agent/pilot_04/__init__.py` | New (empty) |
| `backend/app01/tests/agent/pilot_04/test_tag_duplicates.py` | New: 14 integration tests |

Commit: `dda0755 feat(tags): reject duplicate tag names per session user`. The working tree is clean apart from the sandbox placeholder dotfiles in the repository root, which were ignored as the command sheet says. Nothing in `.agent-input/` or `.agent-evidence/` was staged.

### Implementation

`validate_name` receives the name after DRF `CharField` has trimmed it. It looks up a `Tag` with the same name owned by `request.session['user_id']`. On update it leaves out `self.instance`. If a match exists it raises `serializers.ValidationError`, which DRF returns as HTTP 400 `{"name": [...]}`, before anything is saved. The comparison is an exact `name=` lookup, which is case-sensitive on SQLite. Views, models, and permissions were not changed.

## Test IDs and cycle log

All 14 tests were written before any implementation change. Their RED runs were recorded before the change too: every RED `before/` snapshot has `serializers.py` sha256 `a307f603…`, and the GREEN snapshots have `80478ae3…`. No test is `post-implementation`.

Prefix for every test ID: `app01/tests/agent/pilot_04/test_tag_duplicates.py::`

| Test | Req | Kind | RED record (classification) | GREEN record |
| --- | --- | --- | --- | --- |
| `test_r1_create_duplicate_name_returns_400_with_name_key_and_creates_nothing` | P3-R1 | behavior-development | R1-01-red (valid-behavioral-failure) | R1-01-green |
| `test_r1_create_name_duplicate_after_trimming_whitespace_returns_400` | P3-R1, trim definition | behavior-development | R1-02-red (valid-behavioral-failure) | R1-02-green |
| `test_r2_put_to_name_of_other_owned_tag_returns_400_and_keeps_both_names` | P3-R2 | behavior-development | R2-01-red (valid-behavioral-failure) | R2-01-green |
| `test_r2_patch_to_name_of_other_owned_tag_returns_400_and_keeps_both_names` | P3-R2 | behavior-development | R2-02-red (valid-behavioral-failure) | R2-02-green |
| `test_r2_patch_to_other_owned_name_after_trimming_whitespace_returns_400` | P3-R2, trim definition | behavior-development | R2-03-red (valid-behavioral-failure) | R2-03-green |
| `test_r3_create_unique_name_returns_201_and_persists_for_session_user` | P3-R3 | characterization | R3-01-red (already-green) | — |
| `test_r3_create_name_owned_only_by_other_user_returns_201` | P3-R3, own-tags-only definition | characterization | R3-02-red (already-green) | — |
| `test_r3_create_name_differing_only_in_case_returns_201` | P3-R3, case-sensitive definition | characterization | R3-03-red (already-green) | — |
| `test_r3_put_with_own_current_name_returns_200` | P3-R3 | characterization | R3-04-red (already-green) | — |
| `test_r3_patch_with_own_current_name_after_trimming_returns_200` | P3-R3, trim definition | characterization | R3-05-red (already-green) | — |
| `test_r3_put_to_name_not_owned_returns_200_and_renames` | P3-R3 | characterization | R3-06-red (already-green) | — |
| `test_r3_patch_to_name_not_owned_returns_200_and_renames` | P3-R3 | characterization | R3-07-red (already-green) | — |
| `test_r3_patch_to_name_owned_only_by_other_user_returns_200` | P3-R3, own-tags-only definition | characterization | R3-08-red (already-green) | — |
| `test_r3_patch_to_name_differing_only_in_case_returns_200` | P3-R3, case-sensitive definition | characterization | R3-09-red (already-green) | — |

**Why the RED runs are valid (P3-R1, P3-R2):** each of the five runs failed with an unhandled `django.db.utils.IntegrityError: UNIQUE constraint failed: tags.name, tags.user_id`. Django logged "Internal Server Error", meaning HTTP 500 instead of 400. Fixtures, imports, and the database setup all worked. The failure shows the missing behavior: the duplicate reached the database's `unique_together` constraint because the serializer never checked for it. The serializer doesn't include `user`, so DRF's `UniqueTogetherValidator` doesn't apply.

**Why the characterization tests were kept as written (P3-R3):** all nine passed at the RED gate. I reviewed each one. They send valid payloads and check the status code, the response body, and the stored rows, including the other user's tags and the sibling tag. So they pass because the conflict-free behavior already exists, not because the tests are weak. P3-R3 says these writes "keep working as before", so this is expected. No implementation change was made for them, and they serve as regression guards for the new validator. All 14 tests run real sessions, views, serializers, and SQLite. Nothing is substituted.

**Refactor:** skipped, so there is no refactor record. The change is a single 12-line method with no duplication, and there is no clearer structure within the spec's scope. Only one commit was made.

**Regression:** `regression-01` ran after GREEN and before the commit: 17 passed (14 new plus 3 existing characterization tests), 0 failed, 0 skipped.

Cycle log: `../.agent-evidence/pilot-04/tdd-log.jsonl`, with 14 lines, one per test.

## Command-record locations

All are under `../.agent-evidence/pilot-04/` relative to `backend/`. Each contains `command.json`, `output.log`, `before/`, and `after/`.

- RED: `R1-01-red`, `R1-02-red`, `R2-01-red`, `R2-02-red`, `R2-03-red`, `R3-01-red` … `R3-09-red` (14 records)
- GREEN: `R1-01-green`, `R1-02-green`, `R2-01-green`, `R2-02-green`, `R2-03-green`
- Regression: `regression-01`
- Verification: `verify-check`, `verify-coverage-run`, `verify-coverage-report`

There were no retries and no invalid records. All attempts are preserved.

## Verification summary

```
VERIFICATION REPORT
==================

Build:     PASS (verify-check: "System check identified no issues (0 silenced).")
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     PASS (17/17 passed, 0 skipped; verify-coverage-run; also regression-01)
Coverage:  app01/serializers.py statements 43/54 covered, 14 branches, 1 partial (74%);
           app01/views.py statements 64/148 covered, 40 branches, 4 partial (37%);
           TOTAL statements 191/309 covered, 58 branches, 5 partial (56%)
           (verify-coverage-report; the report shows Branch/BrPart columns,
           not a missed-branch count)
Security:  PASS (0 issues; the only match is the test-fixture password "secret123")
Diff:      1 file changed, 2 files added (commit dda0755)

Overall:   READY for human review
Target:    NOT APPLICABLE (local-only attempt)

Issues to Fix:
1. None blocking. See the limitations below.
```

Coverage notes: the one uncovered line of new code is `serializers.py:15`. That is the early `return value` when the request has no `session['user_id']`. Lines 55–64 (`NoteSerializer.update`) are existing code this change doesn't touch. No coverage threshold was applied; the threshold is the human's decision.

The only warning is a google-api-core `FutureWarning` about Python 3.11 support. It comes from the environment and is unrelated to this change.

## Remaining limitations

1. **Anonymous requests are not tested.** When there is no session user, the validator skips the check (line 15). An anonymous POST still gets 400 from the existing `perform_create`, but no test covers that path. I didn't add one because authorization is out of scope for PILOT-03.
2. **Concurrent requests.** The check runs before saving. Two simultaneous requests with the same name could both pass it, and the second would hit the database `unique_together` constraint, which is still an unhandled 500. No test covers this, and the spec doesn't mention it.
3. **Database backends.** Tested only on SQLite, where `=` is case-sensitive. On MySQL with a case-insensitive collation, the exact lookup and the database constraint would treat `Work` and `work` as equal. The spec puts collation behavior out of scope.
4. **Duplicates are judged against the session user.** On update, they are checked against the session user's tags, not `instance.user`. These are the same today because `get_queryset` limits tags to the session user, and the spec says "Only tags owned by the session user count".
5. **Error message.** The text (`此標籤名稱已存在`, "this tag name already exists") is not part of the spec, and only the `name` key is tested.
6. **Tag creation through notes is unchanged.** `tag_names` on the note endpoints uses `get_or_create`, which is out of scope (PILOT-01).

## Unresolved questions

- Should a duplicate that slips past the check due to a race, and is then rejected by the database, also return 400 with a `name` key instead of 500? This is not covered by PILOT-03 v1.
- None of the specification's statements needed clarification during this attempt.
