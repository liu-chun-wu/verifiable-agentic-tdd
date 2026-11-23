# Mutation analysis triage: pilot-04 (operator, 2026-11-23)

Tool: mutmut 3.8.1, run in CI (`NoteGenius-refactored`, run 45043080679) on the frozen candidate `dda0755`. Target: `app01/serializers.py`, the module the attempt changed. Killing suite: the agent's tests only (`app01/tests/agent/pilot_04/`); the hidden reference is excluded. The CI summary splits mutants by scope (decision D37).

| Scope | Killed | Survived | No tests |
| --- | --- | --- | --- |
| Changed function `TagSerializer.validate_name` | 18 | 3 | 0 |
| Other functions of the module (outside this attempt) | 0 | 0 | 42 |

## Survivor triage (changed function)

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `validate_name` #7 | `if request` becomes `if (request) or True` | Equivalent | Through the API the serializer always receives the request in its context, so the condition is always true |
| `validate_name` #20 | Message replaced by `None` | Equivalent under the specification | DRF still returns 400 with a `name` key; the specification leaves the message text unspecified |
| `validate_name` #21 | Message text altered (prefix and suffix) | Equivalent under the specification | Same reason |

## Score

$MutationScore = Killed / ClassifiedNonEquivalent = 18 / 18$ (100%) for the changed function. Before triage: 18 of 21 (85.7%). The 42 mutants of `NoteSerializer` have no pilot-04 tests by design and are outside the specification.

Comparison with pilot-03 (same specification): 18/18 after triage there as well. Pilot-03 had 5 equivalent survivors because its English error message also produced case-change mutants; this attempt's message is in Chinese, so only the replacement and the prefix-suffix mutants appear.

Limitation: one module. Equivalence judgments are the operator assistant's and need human confirmation.
