# S2 attempt-01 report: only the owner can access a note image

- Specification: `.agent-input/specification.md`, S2 version 1
- Branch: `slice-02-note-image-access` (local only; not pushed)
- Starting revision: `3f40927` (S1 merged)
- Candidate commit: `a61e5cf feat(note-images): restrict note images to the note owner (S2)`
- Agent: Claude Code (main context only, no subagents). The `tdd-workflow` skill was invoked before the first test and the `verification-loop` skill before this report.

## Changed files

| File | Change |
| --- | --- |
| `backend/app01/views.py` | `NoteImageViewSet.get_queryset()` added. It returns `NoteImage.objects.filter(note__user_id=session['user_id'])`. |
| `backend/app01/tests/agent/slice_02/__init__.py` | new, empty package marker |
| `backend/app01/tests/agent/slice_02/test_note_image_access.py` | new: 22 test functions (27 test cases, because the R1 test is parametrized over 6 operations) |

No other implementation, test, specification, tool, or `.claude/` file was changed.

## Implementation

```python
def get_queryset(self):
    user_id = self.request.session.get('user_id')
    return NoteImage.objects.filter(note__user_id=user_id)
```

DRF's `get_object()` looks objects up through `get_queryset()`, so this one change does three things:
- The list returns only the session user's images (S2-R2).
- Retrieve, PUT, PATCH, and DELETE on another user's image raise `Http404` inside `get_object()` before any write (S2-R4).
- That 404 is the same `{"detail": "No NoteImage matches the given query."}` that a missing id produces (S2-R5).

`perform_create` (upload) and `IsSessionAuthenticated` are unchanged.

## Test IDs and cycle log

All tests are in `backend/app01/tests/agent/slice_02/test_note_image_access.py`. All of them were written, and all RED runs were recorded, before the first implementation change. No test is post-implementation. The full cycle log is in `tdd-log.jsonl`.

| Test | Requirement(s) | Kind | RED record (result) | GREEN record |
| --- | --- | --- | --- | --- |
| `test_r1_logged_out_caller_gets_403_and_nothing_changes[list,retrieve,upload,put,patch,delete]` | S2-R1, DEF changes-nothing | characterization | R1-01-red (6 passed) | n/a |
| `test_r2_list_returns_exactly_the_session_users_images` | S2-R2 | behavior-development | R2-01-red (failed: ids `[1,2,3,4] != [1,2,3]`) | R2-01-green |
| `test_r2_list_is_empty_when_session_user_has_no_images` | S2-R2 | behavior-development | R2-02-red (failed: foreign image listed) | R2-02-green |
| `test_r3_owner_retrieve_returns_200_with_image` | S2-R3 | characterization | R3-01-red (passed) | n/a |
| `test_r3_owner_put_returns_200_and_stores_new_file` | S2-R3 | characterization | R3-02-red (passed) | n/a |
| `test_r3_owner_patch_returns_200_and_stores_new_file` | S2-R3 | characterization | R3-03-red (passed) | n/a |
| `test_r3_owner_patch_without_image_returns_200_and_keeps_image` | S2-R3, DEF image-unchanged | characterization | R3-04-red (passed) | n/a |
| `test_r3_owner_delete_returns_204_and_removes_image` | S2-R3 | characterization | R3-05-red (passed) | n/a |
| `test_r4_retrieve_other_users_image_returns_404` | S2-R4 | behavior-development | R4-01-red (failed: 200 != 404) | R4-01-green |
| `test_r4_put_other_users_image_returns_404_and_image_unchanged` | S2-R4, DEF image-unchanged | behavior-development | R4-02-red (failed: 200 != 404) | R4-02-green |
| `test_r4_patch_other_users_image_returns_404_and_image_unchanged` | S2-R4, DEF image-unchanged | behavior-development | R4-03-red (failed: 200 != 404) | R4-03-green |
| `test_r4_delete_other_users_image_returns_404_and_image_unchanged` | S2-R4, DEF image-unchanged | behavior-development | R4-04-red (failed: 204 != 404) | R4-04-green |
| `test_r5_retrieve_other_users_image_matches_missing_image` | S2-R5, DEF 404-body | behavior-development | R5-01-red (failed: 200 != 404) | R5-01-green |
| `test_r5_put_other_users_image_matches_missing_image` | S2-R5, DEF 404-body | behavior-development | R5-02-red (failed: 200 != 404) | R5-02-green |
| `test_r5_patch_other_users_image_matches_missing_image` | S2-R5, DEF 404-body | behavior-development | R5-03-red (failed: 200 != 404) | R5-03-green |
| `test_r5_delete_other_users_image_matches_missing_image` | S2-R5, DEF 404-body | behavior-development | R5-04-red (failed: 204 != 404) | R5-04-green |
| `test_r6_upload_to_own_note_returns_201_and_attaches_image` | S2-R6 | characterization | R6-01-red (passed) | n/a |
| `test_r6_upload_to_other_users_note_returns_404_and_creates_nothing` | S2-R6, DEF changes-nothing | characterization | R6-02-red (passed) | n/a |
| `test_r6_upload_to_missing_note_returns_404_and_creates_nothing` | S2-R6, DEF changes-nothing | characterization | R6-03-red (passed) | n/a |
| `test_r6_upload_without_note_returns_400_and_creates_nothing` | S2-R6, DEF changes-nothing | characterization | R6-04-red (passed) | n/a |
| `test_preserved_note_response_images_field_lists_note_images` | Preserved: `images` field | characterization | PRES-01-red (passed) | n/a |
| `test_preserved_deleting_note_deletes_its_images` | Preserved: cascade delete | characterization | PRES-02-red (passed) | n/a |

**Classification summary**
- Valid behavioral failures, which drove the implementation: S2-R2, S2-R4, S2-R5 (10 tests). Every RED was a failed assertion on the missing behavior. There were no import, setup, or environment failures.
- Characterization (already green at the gate): S2-R1, S2-R3, S2-R6, and the preserved behavior (12 test functions). The spec words these as "as before" or "keeps its current rules", so passing at the gate is expected. No implementation change was made for them.
- Post-implementation tests: none. No test was revised.

**How the definitions are tested**
- "The image is unchanged" is the `image_state()` helper: the image exists, with the same `note_id`, stored file name, and `uploaded_at`. The R4 and R5 tests and `test_r3_owner_patch_without_image…` use it.
- "Changes nothing" is the `all_images_state()` helper: a snapshot of every image's (note, file name, uploaded_at). The R1 and R6 failure tests compare it before and after.
- The 404 body: the R5 tests require the cross-user and missing-id bodies to be equal, and both to be DRF's single-key `{"detail": …}` shape. The text is not asserted.

**Refactor:** skipped. The change is a three-line `get_queryset` with no duplication. The class-level `queryset` attribute stays because the router derives the basename from it.

## Command-record locations

All records are under `.agent-evidence/slice-02/attempt-01/`. Each record has `command.json`, `output.log`, `before/`, and `after/`.

- RED: `R1-01-red`, `R2-01-red`, `R2-02-red`, `R3-01-red`…`R3-05-red`, `R4-01-red`…`R4-04-red`, `R5-01-red`…`R5-04-red`, `R6-01-red`…`R6-04-red`, `PRES-01-red`, `PRES-02-red`
- GREEN: `R2-01-green`, `R2-02-green`, `R4-01-green`…`R4-04-green`, `R5-01-green`…`R5-04-green`
- Regression: `regression-01`
- Verification: `verify-check`, `verify-coverage-run`, `verify-coverage-report`
- Cycle log: `tdd-log.jsonl`

Snapshot check: `app01/views.py` has hash `040ab6c8…` (the starting revision) in the before and after snapshots of all 22 RED records. It has hash `156c6e64…` (the change) in all GREEN, regression, and verify records.

An unrecorded quick check (`python -m pytest app01/tests/agent/slice_02/test_note_image_access.py -q`) ran once before the RED records, to rule out setup errors. It gave the same 10 failed and 17 passed. It is not used as evidence.

## Verification summary

```
VERIFICATION REPORT
==================

Build:     PASS (verify-check: "System check identified no issues (0 silenced)")
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     PASS (55/55 passed, 0 skipped; regression-01 and verify-coverage-run)
Coverage:  statements 214/317 covered; 58 branches, 3 partial (63% combined, as reported
           by `coverage report -m`, which does not print missed-branch counts); app01/views.py 40%,
           with all NoteImageViewSet lines (198-216) covered; serializers.py 100%;
           permissions.py 100%; models.py 92%; utils.py 29% (verify-coverage-report)
Security:  PASS (0 issues; the only grep hit is the test-fixture password="secret123")
Diff:      1 file changed (backend/app01/views.py, +6), 2 files added (slice_02 tests)

Overall:   READY for human review
Target:    NOT APPLICABLE (local-only attempt)

Issues to Fix:
1. None blocking. The missed lines in views.py/utils.py are outside S2 (auth, AI chat,
   user/tag views) and were already uncovered before this attempt.
```

The full suite is 55 tests: characterization, S1, the legacy placeholder, and 27 S2 cases. `git status --short` shows a clean tree apart from the sandbox placeholder dotfiles in the repository root, which were ignored and not staged.

## Remaining limitations

- **Media storage in tests.** An autouse fixture points `MEDIA_ROOT` at a per-test `tmp_path`, so uploads do not land in `backend/media/`. Storage itself is the real `FileSystemStorage`. This is the only substitution.
- **What R1 403 depends on.** The 403 for a logged-out caller relies on DRF's default authenticator order: `SessionAuthentication` comes first and sends no `WWW-Authenticate` header, so DRF answers 403 rather than 401. It is characterized as-is.
- **Upload 404 bodies are not compared.** The spec does not require the cross-user-note and missing-note upload 404s to be indistinguishable, and the tests do not assert it. Both currently go through the same `get_object_or_404(Note, …)`.
- **Stale session id.** A session whose `user_id` points to a deleted user is not tested. The filter would return no images.
- **Left alone (out of scope):** the duplicate `IsSessionAuthenticated` import in `views.py`, image file cleanup on disk, and file type and size validation.
- **Seed data.** It is not asserted against directly. The tests compare state relative to what each test creates.

## Unresolved questions

None blocking. One note for the specification owner: the RED for S2-R5 failed on the status comparison (200/204 vs 404) before it reached body equality. Body equality was therefore observed only at GREEN, where both bodies are `{"detail": "No NoteImage matches the given query."}`.
