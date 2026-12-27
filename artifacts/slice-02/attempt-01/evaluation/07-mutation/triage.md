# Mutation analysis triage: S2 attempt-01 (operator, 2026-12-26)

Tool: mutmut 3.8.1, run in CI (`NoteGenius-refactored`, run 51948463237) on the frozen candidate `a61e5cf`. Target: `app01/views.py`, the only module the attempt changed. Killing suite: the agent's tests only (`app01/tests/agent/slice_02/`); the hidden reference, the characterization tests, and the S1 agent tests are excluded. The CI summary splits mutants by scope (decision D37).

| Scope | Killed | Survived | No tests |
| --- | --- | --- | --- |
| Changed function `NoteImageViewSet.get_queryset` | 5 | 0 | 0 |
| Other functions of the module (outside this attempt) | 32 | 5 | 107 |

## Score

$MutationScore = Killed / ClassifiedNonEquivalent = 5 / 5$ (100%) for the changed function, before and after triage. No survivor needs triage in the changed code.

## Survivors outside the changed function (for the record)

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `NoteImageViewSet.perform_create` #12 | Message of the "missing note" `ValidationError` becomes `None` | Equivalent under the specification | S2-R6 requires HTTP 400 and no new image for an upload without `note`; the agent test checks both. DRF still returns 400 with its default message. The message text is not specified |
| `NoteImageViewSet.perform_create` #13 | Same message wrapped in `XX…XX` | Equivalent under the specification | Same reason |
| `NoteImageViewSet.perform_create` #14 | Same message with `ID` in lower case | Equivalent under the specification | Same reason |
| `NoteViewSet.perform_destroy` #6, #7 | Message of the "no permission" `ValidationError` changed | Unreachable through the API | `NoteViewSet.get_queryset` already returns 404 for another user's note, so the ownership check in `perform_destroy` never fails; the function is outside S2 |

The 107 "no tests" mutants are in functions the S2 tests never call (`UserViewSet.create`, `TagViewSet.*`, `NoteViewSet.perform_create`, `perform_update`, and others). mutmut stores their diffs in the same `survivors/` folder as the real survivors (code-reviewer CR-02); the status in `results.txt` tells them apart.

Note on diff coverage: `evaluation/diff-coverage.json` reports 3/3 statements and no changed branches. The change is a single filtered queryset, so coverage and mutation analysis agree here; unlike S1, no surviving mutant points at an untested path.

Limitation: one module, and the killing suite is the agent's tests only. Equivalence judgments are the operator assistant's and need human confirmation.
