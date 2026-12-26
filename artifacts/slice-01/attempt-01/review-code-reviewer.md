# Review: NoteGenius candidate for S1 (parent validation on note writes)

The change is correct and meets S1-R1 to S1-R6. I recommend **APPROVE**: there are no CRITICAL or HIGH findings, only two LOW gaps in the tests. The change only touches `app01/serializers.py`, adding `get_fields` and `validate_parent`, plus 25 new tests.

**How the implementation works**
- **Ownership (S1-R3, S1-R4):** `get_fields` (`serializers.py:32-39`) limits the `parent` field to notes owned by the session user, using `request.session['user_id']` rather than the `user` value in the request body. A note owned by someone else therefore fails exactly like a note that doesn't exist. DRF gives both the same message, which differs only in the submitted id, so S1-R4's "indistinguishable" rule holds by construction.
  - DRF makes a fresh copy of the fields for every serializer, so this filter doesn't carry over between requests.
  - `NoteSerializer` is only used by `NoteViewSet` (`views.py:130-158`), so a request object is always present.
- **No loops (S1-R5, S1-R6):** `validate_parent` (`serializers.py:41-54`) only runs on update, and only when `parent` is in the request. That matches the spec's rule that a request without `parent` doesn't check the stored parent. Starting from the requested parent, it follows parent links upward and rejects the update if it reaches the note being edited.
- **Nothing is saved on rejection:** both checks run inside `is_valid()`, before `perform_*`/`save()`. A rejected request therefore changes nothing, including tags, which is what "the note is unchanged" requires.

## Confirmed findings

| ID | Severity / category | Claim | Evidence | Suggested follow-up | Confidence |
| --- | --- | --- | --- | --- | --- |
| CR-01 | LOW / test gap (surviving mutant) | The guard that stops the upward walk on an already-stored loop is never tested. Mutant `validate_parent__mutmut_13` replaces `visited.add(node.pk)` with `visited.add(None)` and survives. That mutant is a real behavior change: if the requested parent's ancestors contain a stored loop that doesn't include the edited note (e.g. x↔y stored, then `PATCH z {"parent": x}`), the request would loop forever and tie up a worker. The candidate code itself is correct, but the comment's claim that it "stops on loops stored before this rule existed" has no test behind it. Stored loops are out of scope as data, but the request carries a valid `parent`, so S1-R2 applies. | `serializers.py:48,52`; `ci-results/mutation/survivors/…validate_parent__mutmut_13.diff`; `results.txt:29`. The existing stored-loop test sends no `parent` key, so `validate_parent` never runs (`test_note_parent.py:247-257`). | Add a test: store x↔y with `.update()`, then `PATCH z {"parent": x.pk}` and expect 200 with the parent stored (or 400 if the owner decides otherwise). | high |
| CR-02 | LOW / weak assertion on preserved behavior | The spec requires that "`tags` and `tag_names` behavior stay unchanged". The successful PUT tests send `tag_names: ["changed-tag"]` but never check the stored tags (`put_payload`, `test_note_parent.py:111-120`; asserts at `:194-198`, `:287-291`, `:254-257`). Five mutants of `update` survive, including `update__mutmut_1` (`tag_names = None`), which means PUT silently ignores tag changes. The characterization tests don't cover update either, so the full suite wouldn't catch this regression. This candidate doesn't change `update`, so the current risk is low; the gap is in the evidence. | `results.txt:51-52,55-56,68`; `survivors/…update__mutmut_1.diff`, `…_18.diff`; `characterization/test_note_endpoints.py` has no update test. | In one successful PUT test (e.g. `test_r2_put_with_own_parent_stores_parent`), assert the stored tag names equal `["changed-tag"]`. | high |

## Mutant triage for the changed functions (6 of 30 survived)

| Mutant | Triage |
| --- | --- |
| `validate_parent__mutmut_9` to `_12` | **No spec impact.** They only change the error text (or the default "Invalid input."), and the spec doesn't define the text. The response is still 400 with a `parent` key. |
| `validate_parent__mutmut_13` | **Real behavior change**, see CR-01. |
| `get_fields__mutmut_8` | **Equivalent in practice.** It only crashes when there is no request, and every caller goes through `NoteViewSet`, which always passes one. |

The `create` survivors fall outside the changed functions:
- `create__mutmut_3` and `_5` change behavior only if `tag_names` is missing. It is a required field, so it is always present.
- `create__mutmut_16` would very likely be caught by `test_create_note_persists_note_and_tags_for_session_user`. That test wasn't in the mutation run, which used only the agent tests (`review-input/mutation.json`).

## Other checks (no problems found)
- **Spec coverage:** S1-R1 to S1-R6, both Definitions and the delete behavior from "Preserved behavior" each have an integration test. Each test checks the status, the response body and the stored state, using `snapshot()` for title, content, parent, owner and tag links.
- **"Unchanged" tests are strong:** the rejected requests also carry other valid changes (new title, content and tags in PUT), so a test fails if the bad request half-saves.
- **No over-mocking:** the tests use the real `APIClient`, the real session and the SQLite database. The only stub is the autouse Gemini blocker (`conftest.py`).
- **RED evidence:**
  - All 10 new-behavior tests failed first on the starting revision, and they failed on the expected status assertion (201/200 instead of 400), not on import or setup errors.
  - The 15 tests of behavior that already worked are logged as characterization, which is correct (S1-R1, R2 and R4 say "as before").
  - All `tdd-check.json` checks are `true`.
- **GREEN evidence:**
  - The regression run passed 28 of 28 tests (`regression-01`), matching `junit.xml` (28 tests, 0 failures).
  - `serializers.py` has 100% line and branch coverage.

## Questions and missing evidence
- **Q1 (concurrency, possibly out of scope):** checking and saving aren't atomic, and the ancestors aren't locked. Two simultaneous requests from the same user, `PATCH A {parent:B}` and `PATCH B {parent:A}`, could both pass and store a loop, which breaks the goal that links "always form a tree". The spec says nothing about concurrency. Should the spec owner decide whether this matters?
- **Q2 (TDD granularity):** the first changed implementation file appears at `R3-01-green` (10:48:56), and all 10 GREEN runs finish within about 13 seconds after that. So both methods were most likely written in one step, not one RED→GREEN cycle per requirement. The acceptance criteria don't require per-cycle steps, so this is not a violation.
- **Missing evidence:** the raw per-record logs aren't in the packet. The RED/GREEN excerpts and the `output_logs_match_recorded_hashes` result come from the operator tool's summary, and I couldn't check them myself.

## Review Summary

| Severity | Count |
|----------|-------|
| CRITICAL | 0     |
| HIGH     | 0     |
| MEDIUM   | 0     |
| LOW      | 2     |

Advisory recommendation: **APPROVE**

Limitations:
- I couldn't run commands. All runtime claims rest on the packet's records (`tdd-check.json`, `junit.xml`, the coverage and mutation files).
- Results come from SQLite in memory, not MySQL. I see no MySQL-specific behavior in this change.
- The mutation run used only the agent tests.
- DRF's exact error text and its per-request copying of fields were reasoned from how DRF normally behaves. The packet doesn't pin a DRF version, and the R4 "indistinguishable" test passing supports the error-text claim.
- These findings are advisory for the human reviewer.
