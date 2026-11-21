# PILOT-03 review: test coverage and TDD evidence for the duplicate-tag-name check

**Overall:** All three requirements are covered by tests that check real behavior. Every behavior test has a valid RED record, a GREEN record and a regression run. I found no blocking defects. The open items are a race condition the specification doesn't address, a few input combinations that weren't tested, and some process and evidence gaps. All findings are advisory.

## 1. Coverage summary

| Requirement | Tests (all in `candidate/app01/tests/agent/pilot_03/test_tag_duplicates.py`) | Status |
| --- | --- | --- |
| P3-R1 create duplicate → 400, `name` key, nothing written | `test_r1_create_duplicate_name_…` (L59–69), `test_r1_create_duplicate_after_trimming_whitespace_…` (L72–82) | Covered |
| P3-R2 PUT/PATCH rename onto another owned name → 400, both names kept | `test_r2_put_rename_…` (L90–103), `test_r2_patch_rename_…` (L106–119), `test_r2_patch_…_after_trimming_…` (L122–134) | Covered |
| P3-R3 writes without a conflict still work | 8 tests at L142–246 (unowned name, another user's name, case variant, own current name with PUT and with PATCH plus spaces, new name with PUT, another user's name with PATCH, case variant with PATCH) | Covered |

- **Requirements:** 3 of 3 covered.
- **Definitions:**
  - Trimming: R1-02, R2-03, R3-05.
  - Case-sensitive comparison: R3-03, R3-08.
  - Only the session user's tags count: R3-02, R3-07.
- **Operator's mapping** (`evaluation/test-requirement-map.json`): 6 of 6 mandatory rows and 11 of 12 total rows covered. REF-03 is the one missing.
- **Hidden reference tests** (`evaluation/reference-summary.json`): 12 of 12 pass on the candidate. On the baseline, 6 fail and 6 pass, which fits 6 conflict cases and 6 cases where existing behavior should be kept.

## 2. Findings

C = confirmed from packet contents · Q = question for the human reviewer · M = missing evidence

| ID | Severity / category | Type | Claim | Evidence | Suggested follow-up | Confidence |
| --- | --- | --- | --- | --- | --- | --- |
| F-01 | Important / regression risk (concurrency) | C (code) / Q (scope) | The duplicate check runs before the write and takes no lock. Two simultaneous requests can both pass it. The second then hits the database unique constraint and returns HTTP 500, not 400. The data stays correct (the constraint holds), but the 400 required by P3-R1/R2 is not guaranteed under concurrency. No test covers this. | `serializers.py:17-21`; `models.py:64` (`unique_together`); `views.py:171-181` (no `IntegrityError` handling for tags, unlike `UserViewSet.create` at `views.py:126`); attempt-report limitation 1 | The specification owner should decide whether a new specification version must cover the race. The candidate already suggests catching `IntegrityError` in `TagViewSet.perform_create`/`perform_update`. | High that the race exists; medium on whether it's in scope |
| F-02 | Nice-to-have / untested code path | C | The no-session early return (line 16) never runs in either coverage run. None of the 5 surviving mutants sit on this line, but nothing exercises it. A mutant there that still returns early would go undetected. | `evaluation/05-agent-only-coverage-report.txt` (serializers missing 16); `records/verify-coverage-report/output.log:8`; attempt-report limitation 2 | Optional: add one anonymous POST test that checks the current "not logged in" response is unchanged. Authorization is out of scope, so this is low priority. | High |
| F-03 | Nice-to-have / missing input combinations | C | Some combinations of operation and partition are untested: <ul><li>A duplicate created while the user owns several tags (REF-03, marked missing by the operator).</li><li>PUT to a name only another user owns.</li><li>PUT to a case variant.</li><li>PUT with spaces around the tag's own name.</li><li>A PATCH with no `name` field, which is also a non-conflicting write under R3.</li></ul> PUT and PATCH use the same validator, so the risk is low. | `test-requirement-map.json` REF-03; test file L207–246 (variants exist for PATCH only); the PUT counterparts are absent | Optional: add a small PUT/PATCH parameter matrix and a duplicate test with several owned tags. | High |
| F-04 | Minor / weak assertions in places | C | <ul><li>`test_r2_patch_…_after_trimming` (L122–134) doesn't run the `owned_names` check that its sibling tests run.</li><li>`test_r3_patch_to_name_owned_only_by_other_user` (L220–232) and `test_r3_patch_to_case_variant…` (L236–246) don't check the response body.</li><li>The 400 tests only check that a `name` key exists, not that it holds a non-empty error list. The specification requires only the key, so this is acceptable.</li></ul> | Test file lines listed | Optional: add `owned_names` and body checks so all tests are consistent. | High |
| F-05 | Note / limit of the saved-data checks | C | In R1/R2, the "no tag created" and "names unchanged" checks would also pass on the baseline, because the database constraint already blocks the write. Only the status code and the `name` key actually catch the missing behavior. The saved-data checks are still useful against a fix that writes partially, but they are not what made RED fail. | `R1-01-red/output.log:15-31` (500 caused by `IntegrityError`; no row written) | No action needed. Reviewers should not count the saved-data checks as independent evidence that the fix works. | High |
| F-06 | Minor / TDD process | C | All 13 tests were written first, then one implementation change turned all 5 behavior tests GREEN together. Cycles R1-02 through R2-03 are not separate red-to-green steps. Two parts of the logic (leaving out the tag being edited, and filtering to the user's own tags) were never driven by a failing test, because their guard tests were already green. Mutation testing shows those guards do kill mutants of that logic. | `records/CHANGES.md` rows 15:10:17–15:11:36 (only one implementation change, at R1-01-green); `EDITS.md` #4; `tdd-log.jsonl` (`written_before_first_implementation_change: true` for all 13) | The human reviewer should decide whether writing all tests first and fixing once is acceptable for this pilot. | High |
| F-07 | Question / equivalent-mutant labels | Q | <ul><li>Mutant #7 (`if request` → `or True`) is labelled "equivalent" on the grounds that the serializer always gets a request. That holds for `TagViewSet`. `NoteSerializer` also uses `TagSerializer`, but read-only (`serializers.py:32`), so `validate_name` never runs there.</li><li>Mutants #20–23 only change the message text, which the specification leaves open.</li></ul> I agree with all five labels, but they are the operator's judgment. | `evaluation/07-mutation-triage.md`; `07-mutation-summary.txt` (18 killed, 5 survived, 42 with no tests) | A human should confirm the labels. With them, the score is 18/18 non-equivalent; without them it is 18/23 (78.3%). | Medium–high |
| F-08 | Minor / evidence | M | <ul><li>The security scan was not recorded; the report says so itself.</li><li>Types and lint show "NOT RUN".</li><li>The report's gate check names only 2 RED snapshots (R1-01, R3-08).</li></ul> I directly confirmed the pre-change `serializers.py` hash `a307f603…48c9` in R1-01, R1-02, R2-02, R2-03 and R3-08. `CHANGES.md` shows no file changes between any RED runs. | `attempt-report.md:58,66-68,81,89`; `R1-01-red`, `R1-02-red`, `R2-02-red`, `R2-03-red` and `R3-08-red` `command.json:28` | Optionally confirm the hashes for R2-01 and R3-01 to R3-07. Treat the security result as unverified. | High |
| F-09 | Minor / packet completeness | C | `candidate.diff` includes only `serializers.py`. The new test files are absent from it, although they appear in `candidate/` and `records/changes/00-before-first-run.diff`. | `candidate.diff`; `MANIFEST.md` | Use `candidate/` and `changes/00` as the source for test content. | High |
| F-10 | Question / test setup | Q | The seed migration runs in the test database ("✅ 每位使用者皆有三篇筆記…" in the captured output; tag pk 32). The tests use before/after counts and fresh users, so their results don't depend on the seed data. A username clash with seed users can't be ruled out, because migration `0002` is not in the packet. | `R1-01-red/output.log:21`; `R2-01-red/output.log:23`; test file L35–42 | Low priority: check that no seed user is called `p3_owner` or `p3_other`. | Medium |

## 3. TDD evidence by cycle

| Cycle | RED | Failure reason | GREEN | Regression | Test unchanged since RED |
| --- | --- | --- | --- | --- | --- |
| R1-01 | exit 1 | `assert 500 == 400` caused by `IntegrityError`. The behavior is missing; not an environment error. | exit 0 | `regression-01`: 16 passed | Yes (hash `5f03341d…` in RED, GREEN and the manifest) |
| R1-02 | exit 1 | Same, on the trimmed input | exit 0 (same single change) | yes | Yes |
| R2-01 | exit 1 | Same, on PUT | exit 0 (same change) | yes | Yes |
| R2-02 | exit 1 | Same, on PATCH | exit 0 (same change) | yes | Yes |
| R2-03 | exit 1 | Same, on PATCH with the trimmed input | exit 0 (output read) | yes | Yes |
| R3-01 to R3-08 | exit 0, logged as already-green characterization | Correct, since R3 only requires existing behavior to keep working | Not applicable | yes | Yes |

- `EDITS.md` and `CHANGES.md` show no test edits after RED.
- There is one implementation edit, made between the last RED run and the first GREEN run.
- The refactor step was skipped, with a reason given.

## 4. Positive observations

- The tests go through the real API: they use the real session identity, views, serializers and SQLite test database. There is no mocking.
- Negative tests check that saved data is unchanged: overall tag counts, owned tag names, and names re-read from the database after the request.
- Each test isolates one rule, for example a case variant or a name owned only by another user.
- The trimming definition is tested on both the reject and the accept side (R1-02, R2-03, R3-05).
- Setting `raise_request_exception=False` makes RED fail on the status code rather than on a crash in the test.
- The fix is minimal and scoped to the session user. It correctly leaves out the tag being edited, and `NoteSerializer` uses `TagSerializer` read-only, so this change doesn't affect the note endpoints.

## 5. Limitations

- I couldn't run anything. My conclusions on mutants, coverage and reference tests rest on the operator's artifacts.
- The hidden reference tests, `settings.py`, `urls.py`, the migrations and `conftest.py` are not in the packet. I couldn't check the seed data, the database backend or the routes.
- MySQL collation and case-insensitive behavior are out of scope and were not checked.
- I read every RED output log except R3-02, R3-03 and R3-05 to R3-07, and only the R1-01 and R2-03 GREEN outputs. I relied on `CHANGES.md`, `tdd-log.jsonl` and the exit codes in the attempt report for the rest.
