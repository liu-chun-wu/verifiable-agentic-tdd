I've finished reading the packet and am writing up the review. I found **no critical findings**. All six requirements have tests that check the HTTP status, the response body and the saved database state. The TDD evidence is complete and consistent. The gaps are an untested loop guard, one defensive branch with no test, some preserved behaviour that no test checks, and two open questions.

# Review: S1 "validate the parent note on note writes", slice-01 / attempt-01

## 1. Coverage summary

**All 6 requirements (S1-R1 to S1-R6) are covered.** Acceptance criteria 1–3 are all met. All test IDs below are in `app01/tests/agent/slice_01/test_note_parent.py` (diff lines 161–569).

| Req | Tests | Status | Response | Saved state |
|---|---|---|---|---|
| R1 | `test_r1_create_without_parent_key…`, `test_r1_create_with_null_parent…`, `test_r1_put_with_null_parent…`, `test_r1_patch_with_null_parent…`, `test_r1_patch_without_parent_key…`; plus two tests for the "no `parent` key" definition: `test_def_patch_…stored_cross_user_parent`, `test_def_put_…stored_loop` | ✔ | ✔ | ✔ |
| R2 | `test_r2_create_with_own_parent…`, `test_r2_put_…`, `test_r2_patch_…`, `test_r2_patch_move_under_sibling_or_ancestor_is_not_a_loop` | ✔ | ✔ | ✔ |
| R3 | `test_r3_create_…creates_nothing`, `test_r3_put_…unchanged`, `test_r3_patch_…unchanged` | ✔ | `parent` key | count / tags / snapshot |
| R4 | `test_r4_create_…`, `test_r4_put_…`, `test_r4_patch_…`, plus two tests that the R3 and R4 responses match: `test_r4_create_missing_and_cross_user_…indistinguishable`, `test_r4_update_…indistinguishable` | ✔ | key set + error text with the id masked out | ✔ (not in the two matching tests) |
| R5 | `test_r5_put_with_own_id…`, `test_r5_patch_with_own_id…` | ✔ | `parent` key | snapshot |
| R6 | `test_r6_patch_with_child…`, `test_r6_put_with_grandchild…`, `test_r6_patch_with_deep_descendant…` (5 levels); `test_r2_patch_move_under_sibling…` checks the non-loop case | ✔ | `parent` key | snapshot (child snapshot too) |
| Preserved: deleting a parent clears its children | `test_preserved_delete_parent_clears_children_parent` | ✔ | — | ✔ |

**Things I confirmed:**
- **The suite passes on the frozen candidate:** `junit.xml` shows 28 tests, 0 failures, 0 errors.
- **The mutation run tested the frozen code:** the `serializers.py` hash in `MANIFEST.md` line 19 matches `target-at-candidate.py` (line 52) and `summary.txt` line 3.
- **Only `app01/serializers.py` changed** (`tdd-check.json` `implementation_files_changed`; `candidate.diff`).
- **The "note is unchanged" check is thorough.** `snapshot()` (diff lines 88–97) covers title, content, parent, owner and tag links, as the spec's definition requires. The rejected PATCH and PUT requests also carry other valid field changes (e.g. `"title": "should not stick"`).

## 2. Findings

| ID | Impact / category | Claim | Evidence | Suggested follow-up | Confidence |
|---|---|---|---|---|---|
| F1 | **Important**: surviving mutant, untested robustness path (confirmed) | No test exercises the `visited` set that stops the ancestor walk on loops stored before this change. If that guard broke, a PATCH or PUT whose new parent sits on a stored loop that doesn't include the edited note would loop forever (the request hangs). The code comment (`serializers.py:42-44`) says the guard exists, but no test proves it. | Surviving mutant `validate_parent__mutmut_13.diff` (`visited.add(None)`). `test_def_put_without_parent_key_does_not_check_stored_loop` (diff 246-257) sends no `parent`, so `validate_parent` never runs. Coverage reports 100% branch coverage of `serializers.py` (`coverage-summary.txt:8`), but the loop exits on `node is None` in every test, so the "already visited" exit is never taken. | Add a test: stored loop B↔C made with `.update()`, an unrelated note X of the same owner, then PATCH X with `parent=B`. Expect 200 and `parent_id == B` (follows from R2, since B is owned and not a descendant of X). Optionally add a pytest timeout. | High |
| F2 | **Nice-to-have**: surviving mutant, defensive branch not reachable today (confirmed) | The `request is None` fallback in `get_fields` (`user_id=None`, so every parent is rejected) has no test. Coverage hides this because coverage.py does not track branches inside a ternary expression. No current code path builds `NoteSerializer` without a request. | Surviving mutant `get_fields__mutmut_8.diff` (`… or True`). `views.py:130-158` uses the standard ModelViewSet, which always passes the request. `utils.py` never uses the serializer. | Either add a direct serializer test (`NoteSerializer(data=…, context={})` with a `parent` gives an error on `parent`), or record this mutant as unreachable in the current wiring. | High (survives); Medium (impact) |
| F3 | **Info**: mutant triage, equivalent per spec | Four of the six survivors in changed functions only change the R5/R6 error text. The spec leaves error text unspecified, apart from the R3/R4 matching rule (Definitions, `specification.md:33`). Mutant 9 (`ValidationError(None)`) should still return a `parent` key with DRF's default message. That claim comes from my DRF knowledge; I did not run it. | `validate_parent__mutmut_9.diff` through `_12.diff`; `mutation-split.json`: changed functions 24/30 killed. | Mark these four as equivalent. After triage, 24 of 26 relevant mutants are killed; F1 and F2 are the two that remain. | High (9–12 equivalent); Medium (exact DRF output for mutant 9) |
| F4 | **Nice-to-have**: preserved-behaviour gap that existed before this change (confirmed) | No test in the whole suite checks that a successful PUT replaces the tags, although the spec's "Preserved behavior" section names `tag_names` behaviour. The R1 and R2 PUT tests send `tag_names: ["changed-tag"]` but only assert on title and parent. Regression risk from this diff is low, because `update()` was not changed. | Surviving mutants `update__mutmut_1`, `_2`, `_5`, `_6`, `_18`. `put_payload` at diff 111-120; assertions at diff 194-198 and 287-291. The characterization tests (`characterization/test_note_endpoints.py`) never PUT. Of the `create` survivors: `_3` and `_5` look equivalent, because `tag_names` is required on create; `create_16` is probably killed by the two-tag characterization test (`:41-63`), which the mutation run did not include (`pyproject.toml:6`). | Add a check on tag names after `test_r2_put_with_own_parent_stores_parent`. Consider including the characterization tests in the mutation run. | High |
| F5 | **Nice-to-have**: assertion strength (confirmed) | (a) `test_r4_create_with_missing_parent…` (diff 395-403) checks the note count but not the Tag count. The R3 create test does check it (diff 350), so the "changes nothing" proof is weaker for R4 create. (b) The negative tests check `"parent" in body` but not that `parent` is the only error key. The RED runs, which returned 200 or 201 before the change, suggest the payloads are otherwise valid, so the risk is low. | diff 346-351 vs 401-403; diff 368, 385, 417, 431, 480, 494, 513, 531, 550 | Add `Tag.objects.count() == tags_before` to the R4 create test. Optionally assert `set(response.json()) == {"parent"}`. | High |
| F6 | **Question**: how finely TDD was applied (evidence missing, not a failure) | All 10 REDs (10:47:35 to 10:47:52) came before any implementation change. The only reported implementation change shows up at `R3-01-green` (10:48:56), and all 10 GREENs then ran back to back within about 13 s. This looks like one batch implementation of both `get_fields` and `validate_parent`, not a separate red-then-green per cycle. That meets acceptance criterion 2 and every `tdd-check` check, but the packet can't show which code change made which test pass. | `tdd-check.json` `timeline` (lines 34-51); GREEN `started_at` values (lines 289-596) | Ask the operator for the implementation hash recorded with each GREEN, or confirm that batching is acceptable under the course process. | Medium |
| F7 | **Question**: concurrency (outside the stated spec) | The loop check reads ancestors and then saves, with no locking. Two simultaneous PATCHes (A under B, and B under A) could each pass validation and together store a loop. The spec does not mention concurrency, and no test covers it. | `serializers.py:41-54`; `views.py:148-152` (`perform_update`, no transaction or `select_for_update`) | Ask the spec owner whether this is in scope (probably S2 or later). If it is, it needs a design decision, not just a test. | Low–Medium |
| F8 | **Nice-to-have**: read path (preserved response fields) | `get_fields` now also runs on GET. Reading a note that has a stored cross-user parent should still return that parent `id`, because DRF's primary-key field output does not look at the queryset (my DRF knowledge, not executed). No test reads such a note. | `serializers.py:32-39`; only the list tests in `characterization/test_note_endpoints.py:26-37` cover GET | Add a GET detail test for a note with a stored cross-user parent. | Medium |

## 3. TDD evidence per cycle

Every behaviour cycle follows the same pattern:
- a RED run on the starting implementation that fails on an assertion about the missing behaviour (not an import, syntax or setup error);
- a GREEN with exit code 0;
- covered by `regression-01` (10:49:09, 28 passed), which ran after the last GREEN.

`tests_unchanged_after_implementation_began` is true, so no test was edited between RED and GREEN.

| Cycle | RED failure (excerpt) | Valid? | GREEN |
|---|---|---|---|
| R3-01 create, cross-user parent | `assert 201 == 400` | ✔ behavioural | R3-01-green, exit 0 |
| R3-02 PUT, cross-user parent | `assert 200 == 400` | ✔ | R3-02-green |
| R3-03 PATCH, cross-user parent | `assert 200 == 400` | ✔ | R3-03-green |
| R4-04 create, R3/R4 responses match | `201 == 400`; the cross-user request was accepted | ✔ (the RED proves the R3 part; the message-matching part could not fail separately at the start) | R4-04-green |
| R4-05 update, R3/R4 responses match | `200 == 400` | ✔ (same note) | R4-05-green |
| R5-01 PUT, own id as parent | `200 == 400` | ✔ | R5-01-green |
| R5-02 PATCH, own id as parent | `200 == 400` | ✔ | R5-02-green |
| R6-01 PATCH, child as parent | `200 == 400` | ✔ | R6-01-green |
| R6-02 PUT, grandchild as parent | `200 == 400` | ✔ | R6-02-green |
| R6-03 PATCH, depth-5 descendant | `200 == 400` | ✔ | R6-03-green |

**Characterization tests:** 15 tests are logged as already passing at the start (`already-green`), which matches the spec. R1 and R2 are "keeps working as before", R4 single requests are "as before", plus the two definition tests and the delete rule. `test_r2_patch_move_under_sibling…` is tagged S1-R6 and passes at the start. That is correct: it is the check that the loop rule does not reject valid moves. Record count: 25 RED + 10 GREEN + 4 other = 39, matching `records`.

## 4. Positive observations

- **Real integration, no substitutes.** Tests go through DRF's `APIClient` with a real session user, the real viewset and serializer, and a SQLite database. The only stub is the conftest guard that blocks live Gemini calls (`conftest.py`).
- **Tests don't depend on seed data.** Counts are checked as before/after differences, `unused_note_id()` is computed relative to the largest existing id, and the Faker seed data is fixed (`settings_test.py:14`).
- **The R3/R4 matching check is strong.** It compares status, the set of keys, and the full error body with the submitted id masked out, for both create and update.
- **Negative tests isolate the parent rule.** Every required field is supplied (`create_payload`, `put_payload`), and the R6 tests also confirm the descendant itself is untouched (diff 515).
- **The implementation is small and matches the spec's design.** Narrowing the parent queryset to the session user's notes makes cross-user and missing parents fail the same way by construction.
- **Test names map directly to requirement IDs.**

## 5. Limitations

- I could not run anything. Claims about DRF behaviour (the default `ValidationError` message, primary-key field output, and that the viewset always passes the request) come from framework knowledge, not execution.
- I did not recompute the manifest hashes. I compared the listed hash values with each other.
- I took `tdd-check.json`'s own check results at face value. RED and GREEN excerpts are cut short, and there are no per-record implementation hashes (see F6).
- The mutation run selected only the agent tests (`pyproject.toml:6`), so its results for functions outside the change don't reflect the characterization tests.
- I didn't read `coverage.json`, `settings.py`, `urls.py`, `permissions.py`, `admin.py`, or migrations 0001 and 0003 in detail.

These findings are advisory for the human reviewer. I made no edits, comments, approvals or other agent calls.
