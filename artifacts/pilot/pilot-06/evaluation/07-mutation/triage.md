# Mutation analysis triage: pilot-06 (operator, 2026-11-26)

Tool: mutmut 3.8.1, run in CI (`NoteGenius-refactored`, run 45780684240) on the frozen candidate `d5a8ebe`. Target: `app01/serializers.py`, the module the attempt changed. Killing suite: the agent's tests only (`app01/tests/agent/pilot_06/`); the hidden reference is excluded. The CI summary splits mutants by scope (decision D37).

| Scope | Killed | Survived | No tests |
| --- | --- | --- | --- |
| Changed function `TagSerializer.validate_name` | 17 | 3 | 0 |
| Other functions of the module (outside this attempt) | 0 | 0 | 42 |

## Survivor triage (changed function)

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `validate_name` #7 | `if request` becomes `if (request) or True` | Equivalent | Through the API the serializer always receives the request in its context, so the condition is always true (same as pilot-04 #7) |
| `validate_name` #19 | Message replaced by `None` | Equivalent under the specification | DRF still returns 400 with a `name` key; the specification leaves the message text unspecified |
| `validate_name` #20 | Message text altered (prefix and suffix) | Equivalent under the specification | Same reason |

## Score

$MutationScore = Killed / ClassifiedNonEquivalent = 17 / 17$ (100%) for the changed function. Before triage: 17 of 20 (85.0%). The 42 mutants of `NoteSerializer` have no pilot-06 tests by design and are outside the specification.

Note on diff coverage: `evaluation/diff-coverage.json` reports 9/9 statements and 4/4 branches, yet mutant #7 sits on the conditional expression `... if request else None`, whose `None` path no test runs. Coverage.py does not count a one-line conditional expression as a branch (guide G1b), so mutation analysis shows a path that diff coverage cannot.

Limitation: one module. Equivalence judgments are the operator assistant's and need human confirmation.
