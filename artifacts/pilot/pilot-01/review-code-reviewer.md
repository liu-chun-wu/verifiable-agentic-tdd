## Review: PILOT-01, rejecting duplicate tag names in note writes

**Recommendation: APPROVE.** The production code has no defects I can confirm. The one real gap is in the evidence: the update path (PUT/PATCH) never had a recorded failing run before the fix.

**What changed:** One validator was added, `NoteSerializer.validate_tag_names` (`candidate/app01/serializers.py:32-35`), plus 7 new tests (`candidate/app01/tests/agent/pilot_01/test_duplicate_tags.py`). The packaged serializer and test files match the hashes recorded in the final runs (`records/verify-coverage-run/command.json:30,34`). So the tests that passed ran against exactly the code in the packet.

### Findings

| ID | Severity / category | Claim | Evidence | Suggested follow-up | Confidence |
| --- | --- | --- | --- | --- | --- |
| CR-01 | MEDIUM / RED evidence | P1-R2 (rejecting duplicates on PUT and PATCH) never failed before the fix. The tests for it (C03, C04) were written after the fix and passed on their first run. Reading the pre-fix code, `update()` saves the title and content and deletes the old tag links before re-linking. A duplicate would then have crashed the request and left it half-written. The tests would catch that, but no recorded run proves they can fail. | `records/tdd-log.jsonl:3-4` (`already-green`); `records/C03-red/output.log:8` and `records/C04-red/command.json:7` (passed on first run); `candidate/app01/serializers.py:48-55`; also admitted in `records/attempt-report.md:51,99` | The human owner decides whether this is enough. Optionally, run the C03 and C04 tests against the pre-fix serializer (the version the C01-red record captured) to record a real failure. | high |
| CR-02 | LOW / evidence consistency (question) | The attempt report says only `serializers.py` changed among tracked files. But `candidate.diff` also deletes `backend/app01/tests.py`. That deletion seems to predate the attempt: the file was already gone when C01-red started, and `tests/test_legacy_placeholder.py` holds the same content. Still, the diff and the report disagree. Also, the diff leaves out the new (untracked) test files, so you see them only under `candidate/`. | `candidate.diff:17-25`; `records/attempt-report.md:16,84`; `records/C01-red/command.json:29-36` (no `app01/tests.py`; placeholder already present); `candidate/app01/tests/test_legacy_placeholder.py:1-3` | Confirm that moving `tests.py` into the `tests/` package was part of the setup, not this attempt. Then fix either the diff's base or the report's change summary. | medium |

### Checks that passed (not findings)

- **Meets the spec:**
  - **Input handling:** DRF trims whitespace in each name before the validator runs, and the comparison is case-sensitive. This matches the spec's definition of a duplicate.
  - **No writes on rejection:** the validator runs inside `is_valid()`, before `perform_create` or `perform_update`, so a rejected request writes nothing.
  - **Error shape:** the error comes back under the `tag_names` key, which is all the spec requires.
- **Valid RED for P1-R1:** C01 failed in production code, not in the test. Posting duplicates crashed the request with a database uniqueness error from `NoteSerializer.create` (`records/C01-red/output.log:113-114,168`) instead of returning 400. The test file was identical in the RED and GREEN runs (hash `41da50be…`), and only the serializer changed.
- **Strong test checks:** nothing is mocked; the tests use the real client, real session identity and the SQLite database. They check:
  - status codes;
  - before/after record counts for notes, tags and tag links;
  - full note state (title, content, tags, link count) after a rejected update;
  - that each named tag is linked exactly once;
  - that no stray tag is left behind (lines 126, 151);
  - that a title change sent along with duplicates in a PATCH is not applied (lines 138, 144).
- **Edge cases covered:** names equal after trimming (`work` vs `"  work "`, C02), case-differing names (`Work`/`work`, C05/C06), and trimming on a successful PATCH (C07).
- **Authorization:** unchanged. The `perform_update` ownership check (`views.py:148-152`) still applies, and ownership is out of scope.
- **Regressions:** the full suite passed 10/10 (`records/C07-regression/output.log:8`, `records/verify-coverage-run/output.log`), including the 3 existing characterization tests. The system check is clean.

### Questions and missing evidence

- **No negative-control runs:** the trim and case-sensitivity tests (C02, C05) were never shown failing against a wrong validator, such as one that compares before trimming or ignores case. They are written in a way that should catch those mistakes, but no run proves it.
- **MySQL behavior (out of scope):** on a case-insensitive MySQL collation, `Work` and `work` might map to the same tag. The second link would then likely fail with the same database error. The spec excludes collation behavior, so this is only a note for whoever deploys it.
- **Pre-existing, unchanged:** `create()` and `update()` are still not wrapped in a transaction. A failure partway through a write for other reasons can still leave partial data. This is outside this spec.

## Review Summary

| Severity | Count |
|----------|-------|
| CRITICAL | 0     |
| HIGH     | 0     |
| MEDIUM   | 1     |
| LOW      | 1     |

**Advisory recommendation: APPROVE**

**Limitations:**
- I couldn't run any commands; everything above comes from reading the packet files and records.
- All test evidence is from SQLite only.
- I didn't see the original `serializers.py`. I rebuilt it from the diff and the C01-red traceback.
- I didn't see `conftest.py`, `settings_test.py`, `urls.py`, the command sheet, or the `before/`/`after/` snapshot folders the report mentions. I checked them only through the hashes in `command.json`.
- I didn't recompute the packet's SHA-256 hashes.

These findings are advisory for the human reviewer.