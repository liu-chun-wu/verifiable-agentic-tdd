# Mutation analysis triage: pilot-01 (operator, 2026-11-21)

Tool: mutmut 3.8.1 (`operator/mutation-attempt.sh`). Target: `app01/serializers.py` of the frozen candidate. Killing suite: agent-generated tests only (`app01/tests/agent/pilot_01`); hidden reference tests excluded. Runtime: about 3 seconds.

| Status | Count |
| --- | --- |
| Generated | 47 |
| Killed | 40 |
| Survived | 7 |
| Timeout, suspicious, skipped, no tests | 0 |

## Survivor triage

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `validate_tag_names` #2 | Message replaced by `None` | Equivalent under the specification | DRF still returns 400 with a `tag_names` key; the specification leaves the message text unspecified |
| `validate_tag_names` #3, #4, #5 | Message text altered (prefix, case) | Equivalent under the specification | Same reason |
| `create` #3 | `pop('tag_names', [])` default becomes `None` | Equivalent | `tag_names` is a required serializer field, so the key is always present and the default is unreachable |
| `create` #5 | `pop('tag_names', [])` default removed | Equivalent | Same reason |
| `update` #4 | `pop('tag_names', None)` default removed | **Not equivalent: test gap** | A PATCH without `tag_names` raises `KeyError`. Confirmed by an operator probe: a title-only PATCH fails on the mutant and passes on the candidate. Pre-existing behavior outside the specification; no agent test omits `tag_names` on PATCH |

## Score

$MutationScore = Killed / ClassifiedNonEquivalent = 40 / 41$ (97.6%). Without triage: 40 of 47 (85.1%). Six survivors are equivalent; two kinds of equivalence are distinguished above (specification-level and unreachable code).

Limitation: the analysis covers one module (`serializers.py`, 47 mutants). Equivalence judgments are the operator's and need human confirmation.
