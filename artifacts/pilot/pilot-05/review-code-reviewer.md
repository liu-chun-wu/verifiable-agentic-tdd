## Review: PILOT-03 duplicate tag names (pilot-05 / attempt-01)

I found no defects, so I recommend APPROVE. Every requirement maps to code and tests, the 4 surviving mutants make no difference under the specification, and the RED/GREEN record is complete. The rows below are questions and notes, not defects.

**What changed:** One method, `TagSerializer.validate_name`, in `app01/serializers.py:10-18`, plus 13 new tests in `app01/tests/agent/pilot_05/test_tag_duplicates.py`. No other source file changed (`candidate.diff`, `tdd-check.json` `implementation_files_changed`).

### Specification compliance

| Req | Implementation | Tests | Result |
|---|---|---|---|
| P3-R1 (create duplicate → 400, `name` key, nothing created) | The duplicate check only looks at the session user's tags. `ValidationError` raised inside `validate_name` returns `{"name": [...]}` with HTTP 400 | `test_r1_create_exact_duplicate…` and `test_r1_create_duplicate_after_trimming…` check status, the `name` key, the total tag count and the owner's tag names | Met |
| P3-R2 (PUT/PATCH rename to another owned name → 400, both names kept) | `serializers.py:14-15` leaves the tag being renamed out of the check. Validation runs before `perform_update`, so nothing is saved | One PUT test and two PATCH tests (one with surrounding spaces) reload both tags from the database and check their names | Met |
| P3-R3 (non-conflicting writes still work) | Only the session user's tags are checked; the tag being edited is excluded | 8 tests: new name, name owned only by another user, different letter case, same name on PUT, same name with spaces on PATCH, unowned name, other user's name on PATCH, different case on PATCH | Met |
| Duplicate definition (trimmed, case-sensitive) | DRF's `CharField` trims input before `validate_name` runs. Plain `name=value` matching is case-sensitive on SQLite | Trim and case tests exist for both create and update | Met on SQLite (see Limitations) |

**Surrounding code:**
- `TagSerializer` is also nested in `NoteSerializer` (`serializers.py:28`), but as `read_only=True`. So `validate_name` and its `self.context['request']` lookup never run there, and nothing else calls it.
- An anonymous user gets `user_id=None`. The query then matches nothing, and the existing `perform_create` guard (`views.py:173-174`) still rejects the request. Behaviour there is unchanged.
- DRF's automatic `UniqueTogetherValidator` isn't generated because `user` isn't a serializer field. The custom validator is the right approach.

### Tests, mutation and TDD evidence

- **Test inputs and checks:** These are full API tests using a real session and the real ORM. Nothing is mocked except the global Gemini block in `conftest.py`, which is correct. Each test checks both the HTTP response and the database state, not just the status code. Checking only for the `name` key is exactly what the specification asks for.
- **Mutation testing:** 14 of 18 mutants in the changed function were killed (`summary.txt`, `mutation-split.json`). The 4 survivors (`validate_name__mutmut_15..18`) only change the error message text. `ValidationError(None)` falls back to DRF's default message, so the `name` key is still there. The specification says the message text is not specified, so these survivors are equivalent. The 42 "no tests" mutants are in `NoteSerializer.create`/`update`, which this change doesn't touch.
- **RED/GREEN record:** 5 behaviour tests failed first on the starting code, with `IntegrityError: UNIQUE constraint failed: tags.name, tags.user_id`. That is the real 500 path the specification fixes, not a setup error. Each of those 5 then has a passing GREEN record. The 8 R3 tests were correctly labelled "characterization / already-green" and are included in `regression-01` (16 passed) and `junit.xml` (16 tests, 0 failures). All 10 `checks` are true, and the record count adds up (13 + 5 + 4 = 22).
- **Coverage:** `coverage-summary.txt` shows no missed lines in `serializers.py:10-18`.

### Findings, questions and notes

| ID | Severity / category | Claim | Evidence | Suggested follow-up | Confidence |
|---|---|---|---|---|---|
| Q-01 | INFO / question (concurrency) | If two identical create or rename requests arrive at the same moment, both can pass the check before either saves. The second then fails on the database's unique constraint and returns 500 instead of 400. The constraint stops any bad data being saved, and the old code returned 500 on every duplicate, so this isn't a regression. The specification doesn't mention concurrency. | `serializers.py:16` check, then `views.py:175`/`181` save; `models.py:64` `unique_together` | Optional: catch `IntegrityError` in `TagViewSet.perform_create`/`perform_update` and turn it into a `name` error, the same way `UserViewSet.create` does (`views.py:126-127`). That would need a specification decision. | medium |
| N-01 | INFO / test gap | No test sends a PUT with a padded duplicate (e.g. `" Work "`); only PATCH has one. PUT and PATCH run the same validator with the same trimming, so the risk is negligible. | `test_tag_duplicates.py:137-152` (PATCH only) | None needed; could add one for symmetry | high (that it's missing); low impact |
| N-02 | INFO / missing evidence | The full RED/GREEN logs are not in the packet; only excerpts in `tdd-check.json` are. I couldn't check `output_logs_match_recorded_hashes` myself. | `review-input/tdd-check.json` `checks` | Keep the raw logs for audit if the pilot needs it | high |

## Review Summary

| Severity | Count |
|----------|-------|
| CRITICAL | 0     |
| HIGH     | 0     |
| MEDIUM   | 0     |
| LOW      | 0     |

Advisory recommendation: **APPROVE**

**Limitations:**
- I couldn't run any commands. All results come from the packet's CI files.
- The case-sensitive behaviour is only proven on SQLite. MySQL's usual case-insensitive collation would treat `Work`/`work` as duplicates, both in the check and in the unique constraint, which goes against the specification's definition. The specification lists MySQL collation as out of scope.
- Ownership and authorization are out of scope. `views.py:180` (the "not your tag" branch on update) isn't covered by tests, but `get_queryset` already returns 404 for other users' tags.
- These findings are advisory only. I edited nothing and posted no comments.
