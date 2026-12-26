# S1 attempt-01 report: validate the parent note on note writes

- Specification: `.agent-input/specification.md`, S1 version 1
- Branch: `slice-01-parent-validation`; starting revision `00e1c16`
- Candidate commit: `2abdec9` feat(notes): validate parent ownership and reject parent loops (S1). Local only; not pushed.
- Agent: Claude Code (Claude Opus 5.5), main context only, no subagents.

## Changed files (committed in 2abdec9)

| File | Change |
| --- | --- |
| `backend/app01/serializers.py` | `NoteSerializer.get_fields()` limits the `parent` field's queryset to notes owned by `session['user_id']`. `NoteSerializer.validate_parent()` rejects, on update only, a parent that is the note itself or one of its descendants. (+24 lines) |
| `backend/app01/tests/agent/slice_01/test_note_parent.py` | New: 25 integration tests (APIClient, real session, real DB; nothing substituted) |

No other implementation, characterization-test, specification, tool, or `.claude/` file was changed.

### Design notes
- **S1-R3 and S1-R4:** another user's note is now outside the field's queryset, so DRF answers exactly as it does for a missing id: `{"parent": ["Invalid pk \"<id>\" - object does not exist."]}` with HTTP 400. The two responses therefore differ only in the submitted id.
- **S1-R5 and S1-R6:** the check walks upward from the requested parent through `parent` links. If it reaches the updated note, it returns 400 with a `parent` key. A visited set stops the walk on loops stored before this change, which the spec puts out of scope.
- **Note unchanged:** validation fails before `save()`, so the title, content, parent, owner, and tag links stay the same even when the request also carries other valid fields.

## Test IDs and cycle log summary

Full log: `.agent-evidence/slice-01/attempt-01/tdd-log.jsonl`, one entry per test (25 entries). All tests were written before the first implementation change, and every RED was recorded before it too. **No post-implementation tests.**

Prefix: `app01/tests/agent/slice_01/test_note_parent.py::`

| Test | Req | Kind | RED record (result) | GREEN record |
| --- | --- | --- | --- | --- |
| test_r1_create_without_parent_key_returns_201_with_null_parent | R1 | characterization | R1-01-red (passed) | - |
| test_r1_create_with_null_parent_returns_201_with_null_parent | R1 | characterization | R1-02-red (passed) | - |
| test_r1_put_with_null_parent_removes_parent | R1 | characterization | R1-03-red (passed) | - |
| test_r1_patch_with_null_parent_removes_parent | R1 | characterization | R1-04-red (passed) | - |
| test_r1_patch_without_parent_key_leaves_parent_unchanged | R1 | characterization | R1-05-red (passed) | - |
| test_def_patch_without_parent_key_does_not_check_stored_cross_user_parent | R1, definition "no parent key" | characterization | R1-06-red (passed) | - |
| test_def_put_without_parent_key_does_not_check_stored_loop | R1, definition "no parent key" | characterization | R1-07-red (passed) | - |
| test_r2_create_with_own_parent_stores_parent | R2 | characterization | R2-01-red (passed) | - |
| test_r2_put_with_own_parent_stores_parent | R2 | characterization | R2-02-red (passed) | - |
| test_r2_patch_with_own_parent_stores_parent | R2 | characterization | R2-03-red (passed) | - |
| test_r2_patch_move_under_sibling_or_ancestor_is_not_a_loop | R2/R6 boundary | characterization | R2-04-red (passed) | - |
| test_r3_create_with_other_users_parent_returns_400_and_creates_nothing | R3 | behavior-development | R3-01-red (valid: `assert 201 == 400`) | R3-01-green |
| test_r3_put_with_other_users_parent_returns_400_and_note_unchanged | R3, definition "unchanged" | behavior-development | R3-02-red (valid: `assert 200 == 400`) | R3-02-green |
| test_r3_patch_with_other_users_parent_returns_400_and_note_unchanged | R3, definition "unchanged" | behavior-development | R3-03-red (valid: `assert 200 == 400`) | R3-03-green |
| test_r4_create_with_missing_parent_returns_400_and_creates_nothing | R4 | characterization | R4-01-red (passed) | - |
| test_r4_put_with_missing_parent_returns_400_and_note_unchanged | R4, definition "unchanged" | characterization | R4-02-red (passed) | - |
| test_r4_patch_with_missing_parent_returns_400_and_note_unchanged | R4, definition "unchanged" | characterization | R4-03-red (passed) | - |
| test_r4_create_missing_and_cross_user_parent_responses_are_indistinguishable | R4, R3 | behavior-development | R4-04-red (valid: `assert 201 == 400`) | R4-04-green |
| test_r4_update_missing_and_cross_user_parent_responses_are_indistinguishable | R4, R3 | behavior-development | R4-05-red (valid: `assert 200 == 400`) | R4-05-green |
| test_r5_put_with_own_id_as_parent_returns_400_and_note_unchanged | R5, definition "unchanged" | behavior-development | R5-01-red (valid: `assert 200 == 400`) | R5-01-green |
| test_r5_patch_with_own_id_as_parent_returns_400_and_note_unchanged | R5, definition "unchanged" | behavior-development | R5-02-red (valid: `assert 200 == 400`) | R5-02-green |
| test_r6_patch_with_child_as_parent_returns_400_and_note_unchanged | R6, definition "unchanged" | behavior-development | R6-01-red (valid: `assert 200 == 400`) | R6-01-green |
| test_r6_put_with_grandchild_as_parent_returns_400_and_note_unchanged | R6, definition "unchanged" | behavior-development | R6-02-red (valid: `assert 200 == 400`) | R6-02-green |
| test_r6_patch_with_deep_descendant_as_parent_returns_400_and_note_unchanged | R6, definition "unchanged" | behavior-development | R6-03-red (valid: `assert 200 == 400`) | R6-03-green |
| test_preserved_delete_parent_clears_children_parent | preserved on_delete | characterization | preserved-01-red (passed) | - |

Totals: 10 behavior-development tests (all valid behavioral REDs, all GREEN), 15 characterization tests, 0 invalid REDs, 0 revisions, 0 post-implementation tests.

Per requirement:
- **S1-R1, S1-R2:** characterization only. The behavior already existed, so it needed no implementation.
- **S1-R3:** behavior-development.
- **S1-R4:** the rejection of a missing parent is characterization (existing behavior). Indistinguishability from S1-R3 is behavior-development.
- **S1-R5, S1-R6:** behavior-development.

Refactor: **skipped**. The change is two short, commented methods with no duplication, so there is no refactor record and no second commit.

## Command-record locations

All records are under `.agent-evidence/slice-01/attempt-01/`. Each holds `command.json` (argv, exit code, hashes), `output.log`, `before/`, and `after/`.

- **RED (25):** R1-01..R1-07-red, R2-01..R2-04-red, R3-01..R3-03-red, R4-01..R4-05-red, R5-01..R5-02-red, R6-01..R6-03-red, preserved-01-red. All were recorded before `serializers.py` was edited, so each `before/` snapshot holds the starting implementation.
- **GREEN (10):** R3-01..03-green, R4-04-green, R4-05-green, R5-01..02-green, R6-01..03-green.
- **Regression:** regression-01 (28 passed).
- **Verification:** verify-check, verify-coverage-run, verify-coverage-report.

Unrecorded quick checks (not evidence): one full run of the new test file before the RED gate (10 failed, 15 passed, matching the recorded REDs), and one full-suite run after the edit (28 passed).

## Verification summary

```
VERIFICATION REPORT
==================

Build:     PASS (verify-check: "System check identified no issues (0 silenced).")
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     PASS (28/28 passed, 0 skipped; verify-coverage-run, regression-01)
Coverage:  app01/serializers.py statements 59/59, branches 14/14 (100%);
           app01 total: 314 statements, 110 missed; 58 branches, 3 partial (60% combined)
           (verify-coverage-report; no threshold applied)
Security:  PASS (0 issues; only hit is the test-fixture password "secret123")
Diff:      1 file changed (app01/serializers.py), 1 file added (test_note_parent.py)

Overall:   READY for human review
Target:    NOT APPLICABLE (local-only attempt)
```

Diff review: no unintended changes, and no changes outside S1. The untracked root dotfiles in `git status` are sandbox placeholders and were not staged.

## Remaining limitations

1. The fallback for a missing request is never exercised. When the serializer has no `request` in its context, `get_fields()` limits `parent` to `user_id=None`, which matches no note. Coverage does not count this conditional expression as a branch. `NoteViewSet` always passes a request, and no other code uses `NoteSerializer`.
2. Requests without a session user are out of scope. Such a request now gets a 400 on `parent` for any parent id, where before it got a later error. Create was already rejected in `perform_create` without a session.
3. The loop check runs one query per ancestor level. Tree depth limits are out of scope, so I did not optimize it.
4. Stored legacy links are left as they are (out of scope). A request that sends `parent` equal to an existing cross-user parent is rejected, because the rules apply to the submitted value.
5. Some of the `views.py` lines that coverage reports as missed sit in the note write paths: 143 (create without a session), 151 (update of another user's note) and 157 (delete of another user's note). These are out of scope for S1 and untested here.

## Unresolved questions

- **Hiding the error message:** S1-R4 is met by reusing DRF's `does_not_exist` message for both cases. Should the human want a custom message that hides whether the id exists at all, that needs a separate decision. The spec leaves the text open.
- **Re-submitting a stored cross-user parent:** should it be accepted? Under limitation 4 it is now rejected. I read the definitions that way, but a clarification would settle it.
- **No clarification blocked this attempt.**
- **Blocked commands:** the session's permission rules denied 4 helper commands: a shell loop, a multi-command `cat`, an inline Python log updater, and a JSONL validation. Each was redone with the permitted single commands or the Edit tool. No evidence was lost or altered.
