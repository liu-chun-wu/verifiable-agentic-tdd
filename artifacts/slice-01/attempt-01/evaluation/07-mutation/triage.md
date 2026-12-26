# Mutation analysis triage: S1 attempt-01 (operator, 2026-12-26)

Tool: mutmut 3.8.1, run in CI (`NoteGenius-refactored`, run 51937223102) on the frozen candidate `2abdec9`. Target: `app01/serializers.py`, the only module the attempt changed. Killing suite: the agent's tests only (`app01/tests/agent/slice_01/`); the hidden reference and the characterization tests are excluded. The CI summary splits mutants by scope (decision D37).

| Scope | Killed | Survived |
| --- | --- | --- |
| Changed functions `NoteSerializer.get_fields`, `NoteSerializer.validate_parent` | 24 | 6 |
| Other functions of the module (`create`, `update`; outside this attempt) | 34 | 8 |

## Survivor triage (changed functions)

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `get_fields` #8 | `if request is not None` becomes `if (request is not None) or True` | Equivalent | Through the API the serializer always receives the request in its context (`NoteViewSet` is a standard `ModelViewSet`, and no other code builds `NoteSerializer`), so the condition is always true. Same pattern as pilot-04 #7 and pilot-06 #7 |
| `validate_parent` #9 | Message replaced by `None` | Equivalent under the specification | DRF still returns 400 with a `parent` key and the default message `Invalid input.` (checked with the workspace's DRF 3.16.0 on 2026-12-26); the specification leaves the S1-R5 and S1-R6 message text unspecified |
| `validate_parent` #10 | Message text altered (prefix and suffix) | Equivalent under the specification | Same reason |
| `validate_parent` #11 | Message starts with lower case | Equivalent under the specification | Same reason |
| `validate_parent` #12 | Message in upper case | Equivalent under the specification | Same reason |
| `validate_parent` #13 | `visited.add(node.pk)` becomes `visited.add(None)` | Real survivor: untested defensive code | The visited set ends the upward walk when stored links already form a loop that does not contain the updated note. With the mutant, such a request never finishes. Loops stored before this change are out of scope in the specification, so no requirement demands this guard; the agent added it on its own initiative and did not test it. The agent's stored-loop test sends no `parent` key, so `validate_parent` never runs. Both reviewers found the same gap (code-reviewer CR-01, pr-test-analyzer F1) |

## Score

$MutationScore = Killed / ClassifiedNonEquivalent = 24 / 25$ (96.0%) for the changed functions. Before triage: 24 of 30 (80.0%). The only real survivor guards data the specification puts out of scope; it is a test gap, not a specification failure.

Note on diff coverage: `evaluation/diff-coverage.json` reports 16/16 statements and 6/6 branches, yet two survivors sit on paths no test takes: the `None` side of the one-line conditional expression in `get_fields` (coverage.py counts no branch there, guide G1b) and the visited-set exit of the `while` condition, which coverage.py records as one branch arc and does not split by subcondition. Mutation analysis shows paths that diff coverage cannot.

## Outside the attempt (for the record)

The 8 survivors in `create` and `update` are in code the attempt did not change. `update` #1, #2, #5, #6, and #18 show that no test in the suite checks the stored tags after a successful `PUT` (pr-test-analyzer F4, code-reviewer CR-02); this gap existed on the starting revision. `create` #3 and #5 change behavior only when `tag_names` is absent, which the required field prevents.

Limitation: one module. Equivalence judgments are the operator assistant's and need human confirmation.
