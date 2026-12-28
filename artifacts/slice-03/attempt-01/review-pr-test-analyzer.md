# S3 test review: NoteGenius candidate `a97350e` (spec "the owner of a note stays the session user")

The candidate meets the specification and its tests are strong. All six requirements are tested. Every test checks the status code, the response body and the stored state. The full suite passes (91 tests, 0 failures), and 19 of the 20 mutants of the changed function were killed. I found no critical problems. The most important finding is a timestamp anomaly in one RED record (F1). The others are low-risk gaps or notes for the reviewer.

## 1. Coverage summary

**Requirements: 6 of 6 covered.** Line numbers are in `candidate/backend/app01/tests/agent/slice_03/test_note_owner.py`.

| Req | Tests (line) | Kind (`review-input/tdd-check.json`) |
| --- | --- | --- |
| S3-R1 | `test_r1_create_with_own_user_id…` (132) | characterization |
| S3-R2 | `test_r2_create_for_another_user…` (154), `…_without_notes…` (170), `test_r2_r3_…indistinguishable` (202) | behavior-development |
| S3-R3 | `test_r3_create_for_missing_user…` (190); indistinguishability check (202) | characterization + behavior |
| S3-R4 | PUT with own id (220), PATCH with own id (238), PATCH without `user` (254) | characterization |
| S3-R5 | PUT to another user (272), PATCH with other changes (290), PATCH with only `user` (308), `test_r5_r6_…indistinguishable[put/patch]` (354) | behavior-development |
| S3-R6 | PUT with missing user (327), PATCH with missing user (340); indistinguishability check (354) | characterization + behavior |

**Preserved behavior:**
* `user` required on create and PUT: PB-01 (373) and PB-02 (386).
* `user` null or not an integer: PB-03 (402) and PB-04 (415).
* Create without a session: PB-05 (430).
* Another user's note returns 404 for GET, PUT, PATCH and DELETE, whatever `user` is sent: PB-06 (442, 12 cases).
* Earlier characterization, S1 and S2 tests: `regression-01` and `ci-results/tests/junit.xml` (91 tests, 0 failures).

**Acceptance criteria:**
* **AC1 (each requirement has a test checking status, response and stored state):** met.
* **AC2 (new-behavior tests fail on the starting code; working behavior logged as characterization):** met, with one record anomaly (F1). R1, R3, R4 and R6 say "as before", so logging those tests as characterization is correct.
* **AC3 (full suite passes):** met.

## 2. Findings

| ID | Severity / category | Status | Claim | Evidence | Suggested follow-up | Confidence |
| --- | --- | --- | --- | --- | --- | --- |
| F1 | Important / TDD evidence integrity | Question | The R5-01-red record says the run finished 81 ms before it started. Every other RED record lasts about 1 s. None of the tdd-check checks covers timestamp order, so all of them still pass. | `tdd-check.json`, R5-01-red: `red_started_at` 14:32:06.943734, `red_finished_at` 14:32:06.862780. The neighbours R4-03-red (ends 06.793) and R5-02-red (starts 07.061) are in order. | Operator: check the raw R5-01-red log and the clock source. Confirm the record was not regenerated or hand-edited. The failure text (`assert 200 == 400`) looks like a real behavioral failure. | High that the anomaly exists; low on its cause |
| F2 | Nice-to-have / mutation | Confirmed survivor; equivalence is my judgment | `get_fields__mutmut_8` survived. It changes `if request is not None` to `if (request is not None) or True`. The two versions only differ when the serializer has no request. `NoteViewSet` always passes one, so the API cannot reach the difference. | `ci-results/mutation/survivors/…get_fields__mutmut_8.diff`; `summary.txt` "changed functions killed: 19/20". The no-request branch only exists in `serializers.py:37`. | Record it as equivalent at the API level. Add a serializer test without a request only if that use is meant to be supported. | Medium-high |
| F3 | Info / mutation scope | Confirmed | The other 13 survivors are outside S3. `create__mutmut_3/5` change the default of `pop('tag_names', [])`. That default is never used, because `tag_names` is required on create, so these mutants are equivalent. The 10 `validate_parent` survivors are S1 code. The mutation run only used the S3 tests, so they say nothing about how strong the S1 tests are. | `review-input/mutation.json` (tests: `slice_03/`); `summary.txt` (unmutated run: 36 passed, which equals the number of S3 tests); `serializers.py:19, 45-58, 61` | Nothing needed for S3. To judge S1 strength, run mutation testing with the S1 tests. | High |
| F4 | Nice-to-have / regression risk | Confirmed by reading the code; the "before" side is inferred | With no session user, `User.objects.filter(pk=None)` is empty, so a create without a session now fails on the `user` field. The view's own "not logged in" check (`views.py:142-143`) is never reached. The spec leaves this response body unspecified, so this is compliant. Related edge case: a session for a deleted user that sends another existing id probably got 404 from `get_object_or_404` before. It now gets 400. | `serializers.py:37,42`; `views.py:140-146`; `coverage-summary.txt` lists line 143 as missed. No start-revision coverage is in the packet. | Reviewer note only. Decide whether the old check is now dead code. Confirm no client relies on the old message. | High (body change); medium (deleted-user edge) |
| F5 | Nice-to-have / test oracle | Confirmed | The S3 comparison helper is weaker than the S1 one. It replaces the id with a plain string replace and compares only status, key set and the `user` messages. S1 uses a digit-boundary regex over the whole body. The two give the same result today: the body has only `user`, and DRF's "Invalid pk … object does not exist" message contains no other digits. Also, the comparison itself has never been seen to fail. Both related RED runs stopped at the status check first. | `test_note_owner.py:79-86` vs `slice_01/test_note_parent.py:86-97`; RED excerpts R3-02 and R6-03 (`assert 201 == 400`, `assert 200 == 400`) | Optionally reuse the full-body normalizer with the digit-boundary regex. | Medium |
| F6 | Nice-to-have / coverage gap | Confirmed | Every S3 request is sent as JSON. The view also accepts form and multipart bodies. The fix does not depend on the body format, so the risk is low. | `format="json"` on every call in `test_note_owner.py`; no custom parsers on `NoteViewSet` (`views.py:130-158`) | Optionally add one form-encoded create or PATCH naming another user. | Medium |
| F7 | Nice-to-have / preserved behavior | Missing evidence | No S3 test checks the full set of response fields. They check `user`, `id` and individual stored fields. The change only narrows a lookup set, so the risk is low. I did not check every S1 and S2 test for such an assertion. | `test_note_owner.py:132-145, 220-234` | Optionally assert the response keys on 201 and 200. | Medium |
| F8 | Info / evidence completeness | Missing evidence | The tdd-check booleans for "log hashes match" and "tests unchanged after implementation began" cannot be checked independently. The packet has no raw RED/GREEN logs and no copy of the test file at RED time, only excerpts. | `tdd-check.json` `checks`; `packet/MANIFEST.md` lists no run logs | Include the raw logs and the RED-time test file in future packets. | High |

## 3. TDD evidence by cycle

* **Pattern.** All 20 RED runs come first (14:31:55–14:32:21). Then one implementation change to `serializers.py`, adding line 42. Then all 7 GREEN runs (14:33:09–14:33:16), and finally `regression-01` (14:33:18, 91 passed). This is a batch RED→GREEN pattern rather than one cycle at a time. That fits a one-line fix and meets AC2.
* **Seven behavior cycles:**

| Cycle | RED failure | GREEN | Note |
| --- | --- | --- | --- |
| R2-01 | 201 ≠ 400 | yes | |
| R2-02 | 201 ≠ 400 | yes | |
| R3-02 | 201 ≠ 400 | yes | |
| R5-01 | 200 ≠ 400 | yes | timestamps out of order (F1) |
| R5-02 | 200 ≠ 400 | yes | |
| R5-03 | 200 ≠ 400 | yes | |
| R6-03 [put, patch] | 200 ≠ 400 | yes | |

* **RED reasons.** Every RED failed because the behavior was missing, not because of setup, import or syntax problems.
* **Characterization (13 tests).** All passed on the starting code (exit 0). The requirements they cover say "as before" or are listed as preserved, so the classification is correct.
* **What the tool checks.** The implementation change covers one file, and it matches the diff (`candidate.diff` only touches `serializers.py`). The mutation target's hash matches the candidate `serializers.py` (MANIFEST lines 19 and 56).

## 4. What the tests do well

* They run through the real API: real session, real view and serializer, SQLite test database. The only test double blocks the external Gemini call (`conftest.py`). No over-mocking.
* Rejected requests check the stored state, not just the status code:
  * "Nothing is created" counts notes, tags and note-tag links (`counts()`).
  * "The note is unchanged" compares title, content, parent, owner and tag ids (`snapshot()`).
* The update rejection tests send other valid changes alongside the bad `user` (new parent, title and tags). This matches the spec's "even when the request also contained other valid fields".
* Each payload includes every required field, so each test fails only for the rule under test.
* The tests do not depend on seed data. `missing_user_id()` takes the highest user id plus 1000, and every test creates its own users.
* The PATCH-only test also confirms the owner can still read the note (line 308). This is the user-visible symptom from the spec's background.
* PB-06 covers every combination of 4 methods and 3 `user` choices for another user's note.
* The fix is small: one line, using the same approach as the S1 parent rule. That is why another user's id and a missing id give identical errors.
* `serializers.py` has 100% line and branch coverage.

## 5. Limitations

* I could not run tests, mutants or coverage. All conclusions come from the packet's frozen artifacts and from reading the code.
* There are no raw RED/GREEN logs, no RED-time test file and no start-revision coverage. So F1, F4 ("before" side) and F8 cannot be settled here.
* Mutation testing covered only `serializers.py`, using only the S3 tests. `views.py` was not mutated. My call that F2 and the `create` mutants are equivalent is a judgment, not a measurement.
* I read the S1 tests only in part and the S2 tests not at all (I only confirmed they pass in `junit.xml`). The S1 and S2 parts of F7 are therefore unverified.
* The frontend, `/api/users/` (D51) and existing stored notes are out of scope by the specification and were not reviewed.
* These findings are advisory. Nothing was edited, posted, approved or re-run.
