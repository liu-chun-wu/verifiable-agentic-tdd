# Mutation analysis triage: pilot-05 (operator, 2026-11-25)

Tool: mutmut 3.8.1, run in CI (`NoteGenius-refactored`, run 45639726618) on the frozen candidate `b480c0d`. Target: `app01/serializers.py`, the module the attempt changed. Killing suite: the agent's tests only (`app01/tests/agent/pilot_05/`); the hidden reference is excluded. The CI summary splits mutants by scope (decision D37).

| Scope | Killed | Survived | No tests |
| --- | --- | --- | --- |
| Changed function `TagSerializer.validate_name` | 14 | 4 | 0 |
| Other functions of the module (outside this attempt) | 0 | 0 | 42 |

## Survivor triage (changed function)

| Mutant | Change | Classification | Reason |
| --- | --- | --- | --- |
| `validate_name` #15 | Message replaced by `None` | Equivalent under the specification | DRF still returns 400 with a `name` key; the specification leaves the message text unspecified |
| `validate_name` #16 | Message text altered (prefix and suffix) | Equivalent under the specification | Same reason |
| `validate_name` #17 | Message lower-cased | Equivalent under the specification | Same reason |
| `validate_name` #18 | Message upper-cased | Equivalent under the specification | Same reason |

## Score

$MutationScore = Killed / ClassifiedNonEquivalent = 14 / 14$ (100%) for the changed function. Before triage: 14 of 18 (77.8%). The 42 mutants of `NoteSerializer` have no pilot-05 tests by design and are outside the specification.

Comparison with pilot-04 (same specification): 18/18 after triage there. This candidate has fewer mutants because it has no early return for a request without a session user (pilot-04's equivalent mutant #7 came from that guard), and its English message produces the two case-change mutants that pilot-03 also had.

Reference mutation check (D43, T6; records in `evaluation/08-mutation-examples/` and `evaluation/08-mutation-properties/`, private until the release of 2026-11-26, D47): the same 18 mutants killed by the hidden reference instead of the agent's tests. The reference examples (REF-01 to REF-12) kill #1-#14, and the properties (PROP-01 to PROP-03) kill #1-#14; both leave #15-#18. The three suites have identical kill sets.

Limitation: one module. Equivalence judgments are the operator assistant's and need human confirmation.
