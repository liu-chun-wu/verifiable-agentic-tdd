# Mutation analysis triage: pilot-03 (operator, 2026-11-21)

Tool: mutmut 3.8.1 (`operator/mutation-attempt.sh`). Target: `app01/serializers.py` of the frozen candidate. Killing suite: agent-generated tests only (`app01/tests/agent/pilot_03`); hidden reference tests excluded. Runtime: about 18 seconds.

| Status | Count |
| --- | --- |
| Generated | 65 |
| In the changed code (`TagSerializer.validate_name`) | 23 |
| Killed | 18 |
| Survived | 5 |
| No tests (`NoteSerializer.create` 20, `NoteSerializer.update` 22; outside this specification) | 42 |

## Survivor triage

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `validate_name` #7 | `if request` becomes `if (request) or True` | Equivalent | Through the API the serializer always receives the request in its context, so the condition is always true |
| `validate_name` #20 | Message replaced by `None` | Equivalent under the specification | DRF still returns 400 with a `name` key; the specification leaves the message text unspecified |
| `validate_name` #21, #22, #23 | Message text altered (prefix, case) | Equivalent under the specification | Same reason |

## Score

$MutationScore = Killed / ClassifiedNonEquivalent = 18 / 18$ (100%) for the changed code. Without triage: 18 of 23 (78.3%). The 42 mutants in the note serializer have no pilot-03 tests by design and are outside the specification.

Limitation: the analysis covers one module. Equivalence judgments are the operator's and need human confirmation.
