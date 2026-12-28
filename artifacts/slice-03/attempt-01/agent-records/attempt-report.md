# S3 attempt-01 report: the owner of a note stays the session user

Specification: `.agent-input/specification.md` (S3, version 1). Branch `slice-03-note-owner`, starting revision `65fc21c`.
Candidate commit: `a97350e feat(notes): keep the session user as the note owner (S3)` (local only; not pushed).

## Changed files

| File | Change |
| --- | --- |
| `backend/app01/serializers.py` | `NoteSerializer.get_fields` limits the `user` field's queryset to `User.objects.filter(pk=session user_id)` (+4 lines including a comment). |
| `backend/app01/tests/agent/slice_03/__init__.py` | New, empty package file. |
| `backend/app01/tests/agent/slice_03/test_note_owner.py` | New, 20 test functions (36 test cases with parameters). |

How it works: if `user` names another user, the field rejects it with DRF's `PrimaryKeyRelatedField` `does_not_exist` error, `Invalid pk "<id>" - object does not exist.`. An id that matches no user already got this same error. Both cases therefore return the same status, the same keys, and the same message apart from the id (S3-R3, S3-R6). Validation fails before `save()`, so no note, tag, or note-tag link is created or changed. This follows the S1 pattern for `parent`.

## Test IDs, classification, and records

All tests were written, and all RED runs recorded, before the first implementation change. I checked this: no RED record's `before/` or `after/` snapshot contains the new line. Only the GREEN, regression, and verify snapshots contain it.

Prefix: `app01/tests/agent/slice_03/test_note_owner.py::`

| Test | Req | Kind | RED record (result) | GREEN record |
| --- | --- | --- | --- | --- |
| `test_r1_create_with_own_user_id_returns_201_and_session_user_owns_note` | R1 | characterization | R1-01-red (passed) | none |
| `test_r2_create_for_another_user_returns_400_and_creates_nothing` | R2 | behavior-development | R2-01-red (failed: `201 == 400`) | R2-01-green |
| `test_r2_create_for_another_user_without_notes_returns_400_and_creates_nothing` | R2, definition of "another user" | behavior-development | R2-02-red (failed: `201 == 400`) | R2-02-green |
| `test_r3_create_for_missing_user_returns_400_and_creates_nothing` | R3 | characterization | R3-01-red (passed) | none |
| `test_r2_r3_create_rejections_are_indistinguishable` | R2, R3 | behavior-development | R3-02-red (failed: `201 == 400`) | R3-02-green |
| `test_r4_put_with_own_user_id_returns_200_stores_changes_and_keeps_owner` | R4 | characterization | R4-01-red (passed) | none |
| `test_r4_patch_with_own_user_id_returns_200_stores_changes_and_keeps_owner` | R4 | characterization | R4-02-red (passed) | none |
| `test_r4_patch_without_user_key_keeps_owner` | R4 | characterization | R4-03-red (passed) | none |
| `test_r5_put_to_another_user_returns_400_and_note_unchanged` | R5 | behavior-development | R5-01-red (failed: `200 == 400`) | R5-01-green |
| `test_r5_patch_to_another_user_with_other_changes_returns_400_and_note_unchanged` | R5, definition of "unchanged" | behavior-development | R5-02-red (failed: `200 == 400`) | R5-02-green |
| `test_r5_patch_only_user_to_another_user_returns_400_and_owner_can_still_read_note` | R5 | behavior-development | R5-03-red (failed: `200 == 400`) | R5-03-green |
| `test_r6_put_with_missing_user_returns_400_and_note_unchanged` | R6 | characterization | R6-01-red (passed) | none |
| `test_r6_patch_with_missing_user_returns_400_and_note_unchanged` | R6 | characterization | R6-02-red (passed) | none |
| `test_r5_r6_update_rejections_are_indistinguishable[put,patch]` | R5, R6 | behavior-development | R6-03-red (2 failed: `200 == 400`) | R6-03-green |
| `test_preserved_create_without_user_key_returns_400_and_creates_nothing` | preserved | characterization | PB-01-red (passed) | none |
| `test_preserved_put_without_user_key_returns_400_and_note_unchanged` | preserved | characterization | PB-02-red (passed) | none |
| `test_preserved_create_with_null_or_non_integer_user_returns_400[None,not-an-int]` | preserved | characterization | PB-03-red (passed) | none |
| `test_preserved_update_with_null_or_non_integer_user_returns_400[4 params]` | preserved | characterization | PB-04-red (passed) | none |
| `test_preserved_create_without_session_user_returns_400_and_creates_nothing` | preserved | characterization | PB-05-red (passed) | none |
| `test_preserved_other_users_note_returns_404_whatever_user_is_sent[12 params]` | preserved, definition "update reaches only own notes" | characterization | PB-06-red (passed) | none |

Totals: 7 behavior-development, 13 characterization, 0 post-implementation, 0 invalid or revised REDs.
Each failing RED failed on its status assertion, with an application response showing the missing behavior: 201 for a create, or 200 for an update that moved the note. None failed for setup, import, or path reasons.

How the definitions are covered:
- "Another user": an existing user who owns notes and tags (R2-01, R5), and one who owns nothing (R2-02).
- "Nothing is created": note, tag, and note-tag counts compared before and after the request. The request includes a new tag name and another user's existing tag name.
- "The note is unchanged": title, content, parent, owner, and tag-link ids compared before and after. The request also contains valid changes to the title, content, parent (another owned note), and tags.
- "An update reaches only own notes": PB-06 covers GET, PUT, PATCH, and DELETE.
- Indistinguishability: status, sorted keys, and `user` messages compared after masking the submitted id.

## Cycle log

`../.agent-evidence/slice-03/attempt-01/tdd-log.jsonl` (20 lines, one per test function, relative to `backend/`).

## Command-record locations

All under `../.agent-evidence/slice-03/attempt-01/` (relative to `backend/`). Each record holds `output.log`, `command.json`, `before/`, and `after/`.
- RED: `R1-01-red`, `R2-01-red`, `R2-02-red`, `R3-01-red`, `R3-02-red`, `R4-01-red`, `R4-02-red`, `R4-03-red`, `R5-01-red`, `R5-02-red`, `R5-03-red`, `R6-01-red`, `R6-02-red`, `R6-03-red`, `PB-01-red` … `PB-06-red`
- GREEN: `R2-01-green`, `R2-02-green`, `R3-02-green`, `R5-01-green`, `R5-02-green`, `R5-03-green`, `R6-03-green`
- Refactor: none recorded (refactor skipped, see below)
- Regression: `regression-01` (91 passed)
- Verification: `verify-check`, `verify-coverage-run`, `verify-coverage-report`

Unrecorded quick checks, not used as evidence: one full run of the new file before the RED gate (8 failed, 28 passed), and one after the implementation (36 passed).

Refactor: skipped. The change is one queryset assignment beside the matching S1 `parent` restriction, and there was nothing to remove or rename.

## Verification summary

```
VERIFICATION REPORT
==================

Build:     PASS (verify-check: "System check identified no issues (0 silenced).")
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     PASS (91/91 passed, 0 skipped; regression-01, verify-coverage-run)
Coverage:  app01 total 318 stmts / 103 missed, 58 branches / 3 partial, 63%;
           app01/serializers.py 60/60 statements, 14/14 branches (100%);
           app01/views.py 151 stmts / 81 missed, 40 branches / 3 partial (40%) (verify-coverage-report)
Security:  PASS (0 issues; only hit is the test-fixture password "secret123" in test_note_owner.py)
Diff:      1 file changed (serializers.py), 2 files added (slice_03 package)

Overall:   READY for human review
Target:    NOT APPLICABLE (local-only attempt)
```

Diff review: the change stays within S3. The sandbox placeholder dotfiles in the repository root were ignored, as the command sheet says. Nothing under `.agent-input/`, `.agent-evidence/`, `.claude/`, or `tools/` was staged.

## Remaining limitations

1. **Create without a session now fails at a different point.** A `POST` without a session user still returns 400 and creates nothing, as the spec requires (PB-05). But serializer validation now rejects it first, with a `user` field error, because the queryset is empty. Before, `perform_create` raised the list-form error `["使用者未登入"]`. The spec leaves this body unspecified. As a result, `views.py:143` (`perform_create`'s missing-session branch) is no longer reached by any test. It could be unreachable now, unless the session user was deleted after login; in that case validation also fails first.
2. **Unreachable owner check.** `NoteViewSet.perform_update`'s owner-mismatch check (`views.py:151`) was already unreachable, because `get_queryset` limits updates to the session user's own notes. It is unchanged.
3. **The error message reveals nothing new.** It is DRF's default `Invalid pk "<id>" - object does not exist.`. It echoes the submitted id, which S3-R3/R6 explicitly allow.
4. **Out of scope and untouched:** notes stored before this change, `/api/users/` (D51), tags, note images, `/media/`, and the frontend.
5. **Commit attribution:** the commit message uses the exact form from the command sheet (`-m "Agent: Claude Code, S3 attempt-01"`), so it has no `Co-Authored-By` trailer.

## Unresolved questions

None blocking. One item for the specification owner: should a create request without a session keep a specific response body? The spec says it is unspecified, and this attempt changes it from a list-form message to a `{"user": [...]}` field error.
