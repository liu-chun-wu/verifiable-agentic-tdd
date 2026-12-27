# Review: NoteGenius S2 candidate ("only the owner can access a note image")

The candidate meets the specification. It changes one function, `NoteImageViewSet.get_queryset` (`candidate.diff:504-508`, `views.py:204-208`). All six requirements (S2-R1 to S2-R6) have tests that check the status, the response and the stored data. Every new-behavior test has a recorded failure on the starting code, and the full suite passes (55 of 55, `junit.xml`). I found **no critical or important problems**. Everything below is a minor improvement, a question, or missing evidence. I could not run anything, so all of this comes from reading the packet.

## 1. Coverage summary (6 of 6 requirements covered)

| Requirement | Tests (`test_note_image_access.py`) | Status | Response | Stored data |
| --- | --- | --- | --- | --- |
| S2-R1 logged out gets 403 | `test_r1_…` with 6 operations (lines 143-154) | ✔ | weak (see F-01) | ✔ `all_images_state` |
| S2-R2 list shows only own images | `test_r2_list_returns_exactly…` (163-180), `test_r2_list_is_empty…` (184-192) | ✔ | ✔ exact ids and field names | ✔ |
| S2-R3 owner keeps access | `test_r3_*` ×5 (201-276): retrieve, PUT, PATCH, PATCH with no image, delete | ✔ | ✔ | ✔ |
| S2-R4 other user's image gives 404 | `test_r4_*` ×4 (285-331) | ✔ | retrieve only | ✔ `image_state` |
| S2-R5 same as a missing image | `test_r5_*` ×4 (347-399), helper `_assert_indistinguishable` (339-343) | ✔ | ✔ same body, only a `detail` key | ✔ except retrieve |
| S2-R6 upload rules unchanged | `test_r6_*` ×4 (408-461): own note, other user's note, missing note, no `note` | ✔ | ✔ own-note case | ✔ |
| Kept: `images` field in note responses | `test_preserved_note_response_images_field…` (470-480) | ✔ | ✔ | n/a |
| Kept: deleting a note deletes its images | `test_preserved_deleting_note_deletes_its_images` (484-495) | ✔ | n/a | ✔ |
| Kept: older tests still pass | `regression-01` (55 passed) and the CI `junit.xml` (55 tests, 0 failures) | ✔ | | |

**Acceptance criteria**
- **1:** met. Each requirement has at least one test that checks status, response and stored data.
- **2:** met. All 10 new-behavior tests have a valid failure recorded, and 12 tests are logged as characterization.
- **3:** met. The full suite passes.

## 2. Findings

| ID | Severity / category | Claim | Evidence | Suggested follow-up | Confidence |
| --- | --- | --- | --- | --- | --- |
| F-01 | Nice-to-have · weak assertion | The S2-R1 test only checks that the body has no `id` key. It never checks what the 403 body is. The spec only asks for 403 and no change, so the test complies. A wrong 403 body would still pass. | `test_note_image_access.py:152-154` | Optionally assert the body is DRF's standard 403 body (a single `detail` key). | High (confirmed) |
| F-02 | Nice-to-have · surviving mutants (equivalent under the spec) | Three mutants of `NoteImageViewSet.perform_create` survive. They only change the error text of the 400 response for an upload without `note`. S2-R6 only requires 400 and no new image, and the test checks exactly that (status and stored data, lines 458-461). Under the spec these mutants are equivalent to the original code. | `survivors/…NoteImageViewSet…perform_create__mutmut_12/13/14.diff`; `results.txt:139-141` | A human should mark them as equivalent. Only assert the 400 body if the spec owner wants it fixed. | High |
| F-03 | Info · surviving mutants outside the change | Two mutants of `NoteViewSet.perform_destroy` survive. They also only change the error text, in a branch the API cannot reach: `NoteViewSet.get_queryset` (`views.py:134-138`) already returns 404 for other users' notes. This function was not changed. | `survivors/…NoteViewSet…perform_destroy__mutmut_6/7.diff`; `results.txt:88-89` | None for this slice. | High |
| F-04 | Nice-to-have · test oracle | The S2-R3 retrieve test checks that `uploaded_at` is present, not that it equals the stored value. The PUT and PATCH tests check the stored file name but not that the file exists in storage. | lines 211, 226-231, 245-249 | Optionally compare `body["uploaded_at"]` with the stored value, and check that the new file exists in storage. | High |
| F-05 | Info · how the oracles are split | The S2-R4 PUT, PATCH and DELETE tests check status and stored data but not the response body. The body is checked in the matching S2-R5 tests, which also check stored data. The S2-R5 retrieve test does not check stored data, which is low risk for a GET. Together the tests satisfy acceptance criterion 1. | lines 297-331; 339-343; 347-354 | None needed. | High |
| F-06 | Question · edge case not in the spec | An upload with a non-numeric `note` (for example `"abc"`) probably gives HTTP 500, not 400 or 404. The cause is Django's `get_object_or_404`, which does not catch the `ValueError`. This existed before the candidate (`target-at-start.py:209`) and S2-R6 does not cover it. | `views.py:215` | Ask the spec owner whether this belongs in a later slice. | Medium (inferred, not run) |
| F-07 | Nice-to-have · regression risk | The new queryset has no ordering, so the list order depends on the database. This matches the old behavior (`NoteImage.objects.all()`), and the spec defines no order. The test sorts the ids, so it is not flaky. If pagination is added later, the order becomes a problem. | `views.py:208`; test line 175 | Consider adding an ordering such as `.order_by('pk')` in a later slice. | High |
| F-08 | Info · how TDD was done | All 22 failing-first runs were recorded first (12:30:17 to 12:30:49). Then one implementation change made all 10 new-behavior tests pass together (12:31:35 to 12:31:45). Each cycle still has fail → pass → full regression run. But the 10 passes do not show 10 separate changes. This is expected, because one queryset filter covers S2-R2, R4 and R5. | `tdd-check.json` timeline lines 34-51; green times per test; `regression-01` at 12:31:47 | None needed. Just note it when reading the TDD evidence. | High |
| F-09 | Missing evidence · scope of the mutation run | The mutation run only used the S2 tests. So "no tests" for 107 mutants means those tests were not run against them. It does not mean the whole suite misses them. In the changed function, 5 of 5 mutants were killed. | `pyproject.toml:6`; `summary.txt:8-15` | Read "no tests" as out of scope. A full-suite mutation run would be needed for wider claims. | High |
| F-10 | Missing evidence · TDD records | The packet has only excerpts of the fail/pass runs. It has neither the full logs nor the test file as it was at the failing run. The claims that tests were not edited after implementation began and that logs match their hashes rest on the TDD-check tool. Spot checks agree: the excerpt lines match the current test file at lines 175, 192, 291 and 340. | `tdd-check.json:24-33` | Keep the raw logs and the test file's hash at the failing run in later packets. | Medium |

## 3. TDD evidence per cycle

**New-behavior cycles: 10 of 10 have a valid failure on the starting code, then a pass.**

| Cycle | Failure reason (from the excerpt) | Valid failure? | Pass |
| --- | --- | --- | --- |
| R2-01 | list returned `[1,2,3,4]` instead of `[1,2,3]` (the other user's image leaked) | ✔ missing behavior | exit 0 |
| R2-02 | list returned the other user's image instead of `[]` | ✔ | exit 0 |
| R4-01, 02, 03 | got 200 instead of 404 | ✔ | exit 0 |
| R4-04 | got 204 instead of 404 (the other user's image was deleted) | ✔ | exit 0 |
| R5-01, 02, 03 | other user's image gave 200, missing id gave 404 | ✔ | exit 0 |
| R5-04 | other user's image gave 204, missing id gave 404 | ✔ | exit 0 |

- None of the failures is an import, syntax or setup error.
- A regression run (`regression-01`, 55 passed) follows the last pass.
- All 10 TDD-check flags are `true`, and its verdict is `red_gate: pass`.

**Characterization tests: 12, all already passing.** These are R1 (one record covering 6 operations), R3-01 to 05, R6-01 to 04 and PRES-01 to 02. I checked against the starting code (`target-at-start.py:198-210`), and the labels are correct:
- The 403 permission already existed.
- The owner already had full access through the unfiltered queryset.
- Uploads were already limited to the owner's notes through `get_object_or_404(Note, id=…, user_id=…)`.

## 4. Positive observations

- **Little mocking.** The tests use the real DRF client, a real session, the real viewset, serializer and permission, the real SQLite database and real file storage. Only `MEDIA_ROOT` points to a per-test temporary folder (lines 36-38). Gemini is blocked globally (`conftest.py`).
- **Failed requests are checked against stored data.** `image_state` and `all_images_state` (lines 81-95) follow the spec's definitions of "the image is unchanged" and "changes nothing" exactly.
- **The S2-R5 test compares like with like.** It sends the same request to another user's image and to a missing id, and requires the same status and body (lines 339-343).
- **Good test cases.** PATCH is tested with and without an image. The list test spreads images over several notes. The empty-list test makes sure another user's image exists (line 187), so a filter that does nothing could not pass. Missing ids are worked out from the highest existing id, so they don't rely on seed-data ids. The delete test checks that a sibling image stays.
- **Tests stay correct even though seed data exists.** Migration 0002 adds users and notes but no images. No test depends on it.
- **The implementation is small and safe.** `Note.user` cannot be null (`models.py:23-26`), so a session without a user id matches no images.
- **Test names are clear** and map directly to requirement IDs.

## 5. Limitations

- I could not run tests or mutants. All results come from the packet (`junit.xml`, coverage files, `tdd-check.json`, the mutation files). F-06 is inferred from reading the code.
- The raw run logs and the test file as it was at each failing run are not in the packet (F-10). I relied on the TDD-check tool's claims for those.
- The mutation results list only the five surviving mutants as diffs. The five killed mutants of `get_queryset` are not shown, so I cannot say which kinds of change were tried.
- The coverage files show which lines ran (`views.py:204-216` are not listed as missed), not whether the assertions are strong.
- This review covers S2 only. Notes, tags, users, the frontend and removing image files from disk are out of scope under the spec.
- These findings are advisory. I changed no files, posted no comments, launched no agents and approved nothing.
