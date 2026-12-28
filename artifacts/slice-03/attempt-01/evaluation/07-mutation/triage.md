# Mutation analysis triage: S3 attempt-01 (operator, 2026-12-27)

Tool: mutmut 3.8.1, run in CI (`NoteGenius-refactored`, run 52123718268) on the frozen candidate `a97350e`. Target: `app01/serializers.py`, the only module the attempt changed. Killing suite: the agent's tests only (`app01/tests/agent/slice_03/`, 36 cases); the hidden reference, the characterization tests, and the S1 and S2 agent tests are excluded. The CI summary splits mutants by scope (decision D37).

| Scope | Killed | Survived | No tests |
| --- | --- | --- | --- |
| Changed function `NoteSerializer.get_fields` | 19 | 1 | 0 |
| Other functions of the module (outside this attempt) | 43 | 13 | 0 |

## Score

Before triage: $19 / 20$ killed in the changed function. The one survivor is equivalent, so after triage $MutationScore = Killed / ClassifiedNonEquivalent = 19 / 19$ (100%).

## Survivor in the changed function

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `get_fields` #8 | `if request is not None` becomes `if (request is not None) or True` | Equivalent | The two versions differ only when `NoteSerializer` has no request in its context. Through the API the serializer always receives the request (`NoteViewSet` is a standard `ModelViewSet`, and no other code builds `NoteSerializer`), so the condition is always true. This line was written in S1 and was triaged the same way there (S1 triage, `get_fields` #8). S3 makes the guard also control the `user` restriction, so a future caller without a request would get an `AttributeError` instead of a 400 (code-reviewer CR-02, pr-test-analyzer F2) |

## Survivors outside the changed function (for the record)

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `create` #3 | `validated_data.pop('tag_names', [])` gets the default `None` | Equivalent | `tag_names` is a required field on create, so the default is never used |
| `create` #5 | the same `pop` without a default | Equivalent | Same reason |
| `validate_parent` #1, #2, #3, #6, #7, #9-#14 | S1 parent-loop rules | Outside S3 | S1 code; the S3 tests send only valid own parents, so they do not exercise the loop rules. With the S1 tests, these mutants were killed or triaged in S1 (`artifacts/slice-01/attempt-01/evaluation/07-mutation/triage.md`; #13 is S1 limitation L1) |

Note on diff coverage: `evaluation/diff-coverage.json` reports 1/1 changed statements and no changed branches. As in S2, coverage and mutation analysis agree for the changed line; the only survivor sits on the request-is-`None` side of the conditional on the line above, which coverage.py does not count as a branch (guide G1b).

Limitation: one module, and the killing suite is the agent's tests only. Equivalence judgments are the operator assistant's and need human confirmation.
