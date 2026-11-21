# PILOT-01 test coverage review: duplicate tag names

**Overall:** All three requirements have tests, and the tests hit real code: real API client, real session login, real database, nothing mocked. The new code (`validate_tag_names`, `candidate/app01/serializers.py:32-35`) matches the spec. The main problem is the RED/GREEN record. Only C01 was ever seen failing. The update-path requirement (P1-R2) and the whitespace-trimming case were never seen failing at all. There is also a gap between what the diff contains and what the attempt report says changed. These findings are advisory.

## 1. Coverage summary: 3 of 3 requirements covered

All tests are in `candidate/app01/tests/agent/pilot_01/test_duplicate_tags.py`.

| Req | Tests (cycle, file lines) | Assertions |
| --- | --- | --- |
| P1-R1 (create) | `test_create_with_repeated_tag_name…` (C01, 52-73); `test_create_with_names_equal_after_trimming…` (C02, 76-96) | Status 400; `tag_names` key present; the owner's note, tag and link counts unchanged; total note count unchanged; no note with that title |
| P1-R2 (PUT/PATCH) | `test_put_with_repeated…` (C03, 99-126); `test_patch_with_repeated…` (C04, 129-151) | Status 400; `tag_names` key present; title, content, tag names and link count unchanged; no leftover tag created |
| P1-R3 (distinct names) | `test_create_with_case_differing…` (C05, 154-175); `test_put_with_distinct…` (C06, 178-203); `test_patch_with_distinct…` (C07, 206-225); plus the operator's `test_create_note_persists_note_and_tags_for_session_user` (`characterization/test_note_endpoints.py:41-63`) | Status 201/200; each tag linked exactly once; `Work`/`work` treated as distinct; whitespace trimmed on save |

## 2. Findings

| ID | Impact / category | Claim | Evidence | Suggested follow-up | Confidence |
| --- | --- | --- | --- | --- | --- |
| F1 | **Important**: TDD evidence (confirmed) | P1-R2 and the P1-R1 trimming case were never seen failing. C02, C03 and C04 are labelled "characterization", but they test new behavior: before the fix, all three inputs would have crashed with a database error, not returned 400. These tests have never been shown to catch a missing check. | `tdd-log.jsonl:2-4` (`already-green`, `green_record` = the RED record); `attempt-report.md:51,99`. RED runs at 14:43:48 and 14:44:09 are after the fix (C01-green at 14:43:16). Pre-fix crash path: `C01-red/output.log:113-114,162` | Owner decides whether to accept. If more evidence is wanted, run C02/C03/C04 against the pre-fix `serializers.py` (sha `a307f603…`) in a separately authorized run. Consider correcting the cycle `kind` labels. | High |
| F2 | **Important**: changed after RED (missing evidence) | The test file changed after C01's RED/GREEN runs. The RED traceback puts the `post(` call at line 40; in the final file it is at line 58. That fits 18 lines of helpers (`owned_note_with_tags`, `note_state`) added later. The request block shown in the traceback matches the final lines 58-67. The assertions (69-73) never appear in the RED output, so I can't confirm the checks are the same ones that were tested at RED. | Test file sha: `41da50…` at C01-red/green (`C01-red/command.json:32`, `C01-green/command.json:32`), then `475b80…` (C02-red), `1212648a…` (C04-regression), `3848c2…` (final, matches MANIFEST:14). Line numbers: `C01-red/output.log:62` vs `test_duplicate_tags.py:58`. The `before/`/`after/` snapshot folders cited in `attempt-report.md:58` are not in the packet. | Get the `C01-red/before/…/test_duplicate_tags.py` snapshot and diff the C01 test function against the final file. | High that the file changed; whether the assertions changed is unknown |
| F3 | **Important**: diff vs report mismatch (question) | `candidate.diff` deletes `backend/app01/tests.py`, but the report says only `serializers.py` changed. A file with the same three lines (`tests/test_legacy_placeholder.py`) already existed before the first recorded command, and `tests.py` is missing from every snapshot. This looks like setup work done before the session, but the diff counts it as part of the candidate. | `candidate.diff:17-25`; `attempt-report.md:7-16`; `C01-red/command.json:36`; `test_legacy_placeholder.py:1-3` | Confirm when `tests.py` was moved and that the diff baseline is the pre-setup commit. | Medium |
| F4 | Nice-to-have: RED quality (confirmed) | C01's RED is a real behavior failure, not an environment problem: the test ran and the serializer's `create()` hit a duplicate-link database error. But the request raised before any assertion ran. So the 400 check, the `tag_names` key check and the no-rows-saved checks were never seen failing. | `C01-red/output.log:51,113-114,162,168` | Optional: check that the no-rows-saved assertion would catch a leak, e.g. by reasoning it through or with a separate authorized run. | High |
| F5 | Nice-to-have: boundary | Duplicates that only match after trimming are tested on create only (C02). There is no PUT/PATCH test like `["x", " x "]`. It is the same validator, so risk is low. | `test_duplicate_tags.py:88`; spec Definitions (line 21) | Owner may add an update-path trimming case. | High |
| F6 | Nice-to-have: persisted-state oracle | P1-R1 "no tag or link created" is checked only for the session user's rows (lines 44-49, 71). Notes are checked globally (line 72); tags and links are not. Low risk, because `perform_create` forces the session user (`views.py:140-146`). | Test lines 44-49 and 71-72 | Optional global `Tag`/`NoteTag` count checks. | Medium |
| F7 | Nice-to-have: regression baseline | P1-R3 says "keeps working **as before**", but C05-C07 first ran after the fix. No pre-fix baseline was recorded for PUT/PATCH with distinct names. The only earlier test covers create with `["work","todo"]`. Reading the code, the validator only rejects lists with repeats, so a regression is unlikely. | `tdd-log.jsonl:5-7`; `test_note_endpoints.py:41-63` | Accept based on code reading, or record a pre-fix run. | Medium |
| F8 | Question: regression risk outside the packet | `utils.py` and the frontend aren't in the packet. If anything else builds a `NoteSerializer` with generated tag lists that can repeat, those calls now get a 400 instead of the old crash. That is safer, but callers may not handle it. Full-suite regression is only 10 tests, and `views.py` coverage is 33%. | `verify-coverage-report/output.log:10-11`; `views.py:9-11` (imports `utils`) | Reviewer checks for other `NoteSerializer`/`tag_names` callers. | Low–medium |
| F9 | Question: spec owner (outside spec scope) | On a case-insensitive MySQL setup, `["Work","work"]` passes the validator, but `get_or_create` would then return the same tag twice and crash again. Only SQLite was tested. The spec puts collation out of scope, and the report discloses it. | `serializers.py:33,42-43`; `models.py:64,82`; spec line 27; `attempt-report.md:100` | Consider a later spec, or check the production collation. | Medium |

## 3. RED/GREEN evidence by cycle

| Cycle | RED | GREEN | Regression | Assessment |
| --- | --- | --- | --- | --- |
| C01 (R1) | Exit 1; failed for the right reason (duplicate-link database error, an unhandled server error) | Exit 0, 1 passed | Exit 0, 4 passed | **Complete.** The fix and the GREEN run were issued in the same tool batch. The file hashes confirm the order: `serializers.py` is `a307f6…` in C01-red's after-snapshot and `73166f…` in C01-green's before-snapshot. The test file is identical from RED to GREEN (`41da50…`). See F2 and F4. |
| C02 (R1 trimming) | Passed on first run | Reuses the RED record | Exit 0, 5 passed | **No RED.** New behavior, labelled characterization (F1). |
| C03 (R2 PUT) | Passed on first run | Reuses the RED record | Exit 0, 6 passed | **No RED** (F1). Disclosed. |
| C04 (R2 PATCH) | Passed on first run | Reuses the RED record | 7 passed (sequence in `attempt-report.md:43`; output log not opened) | **No RED** (F1). Disclosed. |
| C05-C07 (R3) | Passed on first run | Reuses the RED record | 8, 9 and 10 passed (C05/C06 from the report table; C07 checked in `C07-regression/output.log`) | Fits real characterization, but there is no pre-fix baseline (F7). |

No refactor step was recorded; skipping it was justified. The last regression run's before/after hashes match the packet's final `serializers.py`, test file and characterization file.

## 4. What the candidate does well

- **No over-mocking:** real API client, real session login, real serializer, view and database.
- **Each test fails only for its own rule:** POST/PUT include the `user` field as the spec asks (spec line 33), so a 400 can't come from a missing field. PATCH sends only partial data.
- **Unchanged state is checked properly:** C03/C04 compare the full note state before and after, pin the starting state, and check no leftover `gamma` tag is created. C04 also confirms the title change sent in the same PATCH is not applied.
- **Strong boundary inputs:** `Work`/`work` (C05, C06) would catch a case-insensitive validator, and `" delta "` (C07) checks trimming on save.
- **Doesn't rely on seed data:** each test uses a uniquely named new user, and the total note count is compared before vs. after rather than to a fixed number.
- **Authorization** is out of scope per the spec, which is fine. Ownership is still respected: the tests use the owner's own session.
- **The attempt report is candid** about the missing P1-R2 RED, the batched edit and run, and SQLite-only testing.

## 5. Limitations

- I couldn't run anything. All findings come from reading the packet's code, logs and hashes.
- I didn't open the `before/`/`after/` snapshot folders. They aren't in the packet, so the C01 test version at RED can't be compared (F2).
- I read every `command.json` in full only for C01-red, C01-green, C01-regression, C02-red and C07-regression, plus parts of C03-red and C04-regression. For the other records I read only the output logs, or not at all (e.g. C04-, C05- and C06-regression).
- These files aren't in the packet: `utils.py`, `urls.py`, `conftest.py`, `settings_test.py` (so I couldn't check `ATOMIC_REQUESTS` or the database setup), the seed migration, and the frontend.
- I can't confirm the packet's `specification.md` is the same file as the `.agent-input/specification.md` the report cites.
- Severities are advisory. Whether to accept missing RED evidence or coverage levels is up to you as the human reviewer.