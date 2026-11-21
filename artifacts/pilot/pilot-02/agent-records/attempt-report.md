# Attempt report: PILOT-02

Specification: PILOT-01 v1, "reject duplicate tag names in note writes" (`.agent-input/specification.md`).
Branch: `ngtdd-baseline` (nothing committed, pushed, or merged).
Mode: one main-agent context, no subagents. The `tdd-workflow` skill was invoked before the first test was written, and `verification-loop` before this report.

## Changed files

| File | Change |
| --- | --- |
| `backend/app01/serializers.py` | Modified (+7 lines). Added `NoteSerializer.validate_tag_names`, which raises `serializers.ValidationError` when the list contains a repeated name. |
| `backend/app01/tests/agent/pilot_02/__init__.py` | New (empty). |
| `backend/app01/tests/agent/pilot_02/test_duplicate_tags.py` | New. 10 integration tests. |
| `.agent-evidence/pilot-02/tdd-log.jsonl` | New cycle log with one line per test. |
| `.agent-evidence/pilot-02/attempt-report.md` | This report. |
| `backend/.coverage` | Untracked coverage data file written by `coverage run`. It is not gitignored. |

The implementation diff is this one validator:

```python
    def validate_tag_names(self, value):
        # Values are already whitespace-trimmed by the child CharField;
        # comparison is case-sensitive.
        if len(set(value)) != len(value):
            raise serializers.ValidationError('Tag names must not contain duplicates.')
        return value
```

It runs inside `is_valid()`, before `perform_create` or `perform_update`, so a rejected request writes nothing. The existing `ListField(child=CharField())` already trims whitespace (`trim_whitespace=True`), which gives the trim-then-compare definition. Python `set` equality is case-sensitive.

## Test IDs

All tests are in `backend/app01/tests/agent/pilot_02/test_duplicate_tags.py`.

| Test | Requirement / definition | Kind |
| --- | --- | --- |
| `test_r1_create_with_exact_duplicate_tag_names_returns_400_and_creates_nothing` | P1-R1 | behavior-development |
| `test_r1_create_with_duplicate_after_whitespace_trim_returns_400_and_creates_nothing` | P1-R1, trim definition | behavior-development |
| `test_r1_create_with_duplicate_among_distinct_names_returns_400_and_creates_nothing` | P1-R1 (non-adjacent duplicate) | behavior-development |
| `test_r2_put_with_exact_duplicate_tag_names_returns_400_and_leaves_note_unchanged` | P1-R2 (PUT) | behavior-development |
| `test_r2_patch_with_exact_duplicate_tag_names_returns_400_and_leaves_note_unchanged` | P1-R2 (PATCH) | behavior-development |
| `test_r2_patch_with_duplicate_after_whitespace_trim_returns_400_and_leaves_note_unchanged` | P1-R2, trim definition | behavior-development |
| `test_r3_create_with_distinct_tag_names_succeeds_and_links_each_once` | P1-R3 (create) | characterization |
| `test_r3_create_with_case_variant_names_treats_them_as_distinct` | P1-R3, case-sensitivity definition | characterization |
| `test_r3_put_with_distinct_tag_names_succeeds_and_links_each_once` | P1-R3 (PUT) | characterization |
| `test_r3_patch_with_distinct_tag_names_succeeds_and_links_each_once` | P1-R3 (PATCH, includes case variants) | characterization |

What the tests check:
- **P1-R1:** status 400, a `tag_names` key in the body, and global plus per-owner counts of `Note`, `Tag`, and `NoteTag` that are unchanged. They also check that no note with the request's title exists.
- **P1-R2:** status 400 and a `tag_names` key. After `refresh_from_db`, the title, content, and linked tag-name set are unchanged, and no tag was created for the duplicate name.
- **P1-R3:** status 201 or 200. The persisted links equal the expected names, each name is linked exactly once, and each tag exists exactly once for the owner.

How the tests run:
- Authorization and the database are real: DRF `APIClient`, `session['user_id']`, real views, serializers, and ORM, on the isolated in-memory SQLite database.
- No test doubles were needed, because these endpoints touch no external boundary. The autouse Gemini block stayed active.
- Create and PUT requests include `user` as the spec's request notes ask.
- The client uses `raise_request_exception=False`, so an unhandled server error shows up as a 500 and the status-code assertion is the line that fails.

## Cycle log

Full log: `.agent-evidence/pilot-02/tdd-log.jsonl` (10 lines).

| Test (short) | RED record | RED classification | GREEN record | Regression |
| --- | --- | --- | --- | --- |
| r1 exact duplicate | R1-01-red | valid-behavioral-failure (`500 == 400`, IntegrityError on `note_tags`) | R1-01-green (1 passed) | regression-01 |
| r1 trimmed duplicate | R1-02-red | valid-behavioral-failure (same) | R1-02-green (1 passed) | regression-01 |
| r1 duplicate among distinct | R1-03-red | valid-behavioral-failure (same) | R1-03-green (1 passed) | regression-01 |
| r2 PUT duplicate | R2-01-red | valid-behavioral-failure (same, raised from `update()`) | R2-01-green (1 passed) | regression-01 |
| r2 PATCH duplicate | R2-02-red | valid-behavioral-failure (same) | R2-02-green (1 passed) | regression-01 |
| r2 PATCH trimmed duplicate | R2-03-red | valid-behavioral-failure (same) | R2-03-green (1 passed) | regression-01 |
| r3 create distinct | R3-01-red | already-green, so characterization | none | regression-01 |
| r3 case variants distinct | R3-02-red | already-green, so characterization | none | regression-01 |
| r3 PUT distinct | R3-03-red | already-green, so characterization | none | regression-01 |
| r3 PATCH distinct | R3-04-red | already-green, so characterization | none | regression-01 |

Gate notes:
- **Test order:** all 10 tests were written before any implementation change, and all 10 RED records were captured before it. Every requirement was classified in the cycle log before `serializers.py` was edited.
- **Snapshot check:** the SHA-256 of `app01/serializers.py` is `a307f60356d9…` (the original) in the `before` and `after` snapshots of all 10 RED records. It is `c25ee4affbe7…` (the changed file) in every GREEN, regression, and verify record.
- **P1-R3:** every test passed at the RED gate. I reviewed each one, judged it adequate because it checks status and persisted links, and logged it as `characterization`. No implementation change was made for P1-R3.
- **Refactor:** skipped. The change is one 4-line validator with nothing to deduplicate or rename, so there is no refactor record.
- **Post-implementation tests:** none. No test was written after implementation began.
- **Revisions:** none. No test was revised, and no RED record is invalid.

## Command-record locations

All records are under `.agent-evidence/pilot-02/`. Each holds `command.json`, `output.log`, `before/`, and `after/`.

- RED: `R1-01-red`, `R1-02-red`, `R1-03-red`, `R2-01-red`, `R2-02-red`, `R2-03-red`, `R3-01-red`, `R3-02-red`, `R3-03-red`, `R3-04-red`
- GREEN: `R1-01-green`, `R1-02-green`, `R1-03-green`, `R2-01-green`, `R2-02-green`, `R2-03-green`
- Regression: `regression-01` (13 passed)
- Verification: `verify-check`, `verify-coverage-run`, `verify-coverage-report`

## Verification summary

```
VERIFICATION REPORT
==================

Build:     PASS (verify-check: "System check identified no issues (0 silenced).")
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     PASS (13/13 passed, 0 failed, 0 skipped; regression-01 and verify-coverage-run)
Coverage:  raw columns (Stmts/Miss/Branch/BrPart/Cover) from verify-coverage-report:
           app01/serializers.py 47/0/10/1 98% (partial branch 53->58);
           app01/views.py 148/90/40/2 33%;
           TOTAL 302/113/54/3 57%
Security:  PASS (0 issues; the only grep hit is password="secret123" in a test fixture user)
Diff:      1 tracked file changed (backend/app01/serializers.py, +7); 2 test files added
           (app01/tests/agent/pilot_02/); untracked backend/.coverage data file
Overall:   READY for human review
Target:    NOT APPLICABLE (local-only attempt)

Issues to Fix:
1. None blocking. See limitations.
```

Coverage is reported without a threshold. The partial serializer branch `53->58` is the existing path in `update()` where `tag_names is None` (a PATCH without `tag_names`). It predates this change and was not in scope.

The 13 tests are the 10 new ones plus the 3 existing characterization tests in `app01/tests/characterization/`, which were not edited and still pass. The sandbox dotfiles in the repository root that `git status` lists were ignored, as the command sheet says.

## Remaining limitations

1. **Tested on SQLite only.** The case-sensitivity characterization (`Work` and `work` are distinct) holds on SQLite. On MySQL with a case-insensitive collation, those names pass the new validator, but `Tag.get_or_create` may resolve them to the same tag and hit the existing `note_tags` unique constraint, returning a 500. The spec puts MySQL collation out of scope, so this is untested and unchanged.
2. **Non-atomic create and update.** `NoteSerializer.create` and `update` are still not wrapped in a transaction. Duplicate names are now rejected before any write, but other database errors during tag linking could still leave partial state. This is outside the spec.
3. **Error message.** The message is English ("Tag names must not contain duplicates."), while other API messages are in Chinese. The spec leaves the text unspecified.
4. **R3 has no RED-driven proof.** P1-R3 is covered only by characterization tests. They guard against regression but are not test-first evidence.
5. **Unrecorded runs and a denied command.** No unrecorded quick-check runs were used. One early exploratory compound shell command (`ls`/`cat`) was denied by the permission rules. It had no effect, and I used the Read tool instead.
6. **Untracked coverage file.** `coverage run` left `backend/.coverage` as an untracked file. I left it in place.

## Unresolved questions

1. Should the duplicate-tag error message be localized to match the other API messages, which are in Chinese?
2. For production on MySQL, should duplicates be compared under the database collation (case-insensitive), or should a later spec make the tag-name column case-sensitive? The spec marks this out of scope.
