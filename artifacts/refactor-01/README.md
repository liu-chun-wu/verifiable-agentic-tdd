# Refactoring record: NoteViewSet ownership checks (refactor-01)

Purpose: the final report's example of a safe, test-protected refactoring (course guideline, Category 3). Approved by the student on 2026-12-28 (D55). The operator assistant (Claude Code, `claude-opus-5-5`) made the change; the implementation agent did not run.

| Item | Value |
| --- | --- |
| Repository | `liu-chun-wu/NoteGenius-refactored` |
| Start | `3905a292fe80ad1a456398971d9b90bc8b8397a3` (`main` after S3) |
| Refactoring commit | `dde95b2` on branch `refactor-note-viewset` |
| Pull request | [#17](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/17) |
| CI | run 52280173820: tests passed; mutation and review skipped because the branch name does not start with `slice-` (`ci-run-52280173820.json`) |
| Merge | merged by the student on 2026-12-28T11:07:43Z as merge commit `d7cca5449224d58ac4ef304e29519fbe5e36155a` (parents `3905a29`, `dde95b2`); CI on `main` run 52282121308 passed (tests and mutation; no slice mutation target in this push) |

## Change

`backend/app01/views.py`: `NoteViewSet.perform_create`, `perform_update`, and `perform_destroy` are removed (7 insertions, 20 deletions); the default `ModelViewSet` methods take over. Each removed check repeated a rule that is already enforced earlier in the request:

| Removed check | Earlier rule that makes it unreachable |
| --- | --- |
| `perform_create`: "使用者未登入" and `get_object_or_404(User, …)` | S3: `NoteSerializer.get_fields` limits `user` to the session user, so a create without a session user or naming anyone else fails validation with 400 (S3 limitation L1) |
| `perform_update`: "無權限修改此筆記" | S2/S3: `get_queryset` returns only the session user's notes, so another user's note gives 404 before `perform_update` |
| `perform_destroy`: "無權限刪除此筆記" | Same as above; S2 mutation triage classed mutants #6-#7 of `perform_destroy` as unreachable |

The login view stores `session['user_id'] = user.id` (an integer) and the default JSON session serializer keeps the type, so the removed `!=` comparisons could not differ for the owner.

## Runs

Each folder holds `output.log` and `command.json` (argv, working directory, start and finish times, exit code, `git_head`, SHA-256 of `views.py`, `serializers.py`, the reference test files, and the log). The runner was a one-time scratch script. The working tree was a scratch worktree of the start commit with the released references `operator/released-references/slice-0{1,2,3}/test_reference_slice_0*.py` copied to `backend/reference_tests/` (untracked, never committed). Coverage data went to a temporary `COVERAGE_FILE`.

| Folder | Command | Result |
| --- | --- | --- |
| `01-before-tests-and-references/` | `coverage run --branch --source=app01 -m pytest app01 reference_tests` at `3905a29` | 168 passed (91 tests on `main` + 77 reference tests) |
| `02-before-coverage-views/` | `coverage report --show-missing --include=app01/views.py` | `NoteViewSet` lines 143, 151, 157 never executed (the three removed checks); 3 partial branches in the file |
| `03-after-tests-and-references/` | same as 01, on the refactored tree | 168 passed |
| `04-after-coverage-views/` | same as 02 | no `NoteViewSet` line missed; 0 partial branches; `views.py` 151 → 135 statements |
| `05-after-django-check/` | `manage.py check --settings=Test.settings_test` | no issues |
| `06-unsafe-variant/` | same as 01, on a scratch copy that also removes `NoteViewSet.get_queryset` (`unsafe-variant.diff`); the copy had no commits, so `git_head` reads `HEAD` | 16 failed, 152 passed: 12 S3 agent tests, 2 characterization tests, 2 S3 reference tests (REF-12, REF-22) |

Run 06 is a control: it shows that the suite fails when a change removes the ownership rule this refactoring relies on.

An earlier run of 01 with `pytest` alone collected only `app01` (`pytest.ini` sets `testpaths = app01`), so it ran 91 tests without the references; it was a wrong command before any change and was deleted and repeated with both paths.
