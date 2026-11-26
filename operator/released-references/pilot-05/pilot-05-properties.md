# Property reference PILOT-05 (operator only; never give to the implementation agent)

Prepared: 2026-11-25 by the operator assistant from the specification only, before any PILOT-05 candidate existed (decision D43). Oracle check by the student: approved 2026-11-25, before launch (D43).
Specification: `operator/specifications/pilot-03.md`, PILOT-03 version 1, SHA-256 `150d2ba00abde50fab890a778e057a47ae77b72b4d77034dc574753b1310a9dc`.
Executable file: `test_properties_pilot_05.py` (this folder). Example reference used with it: `operator/released-references/pilot-03/test_reference_pilot_03.py` (REF-01 to REF-12, unchanged).

## Properties

| Prop ID | Requirement | Generated input | Oracle |
| --- | --- | --- | --- |
| PROP-01 | P3-R1, P3-R3 | One user; 1-8 `POST /api/tags/` requests; each name is fresh or a variant of an accepted name (exact, padded with whitespace, case-swapped) | A create returns 201 when its trimmed name is not owned yet, else 400 with a `name` key and no new tag; after every request the user's tags equal the set of accepted trimmed names |
| PROP-02 | P3-R3 (and P3-R1 for the second user's own names) | User A owns 1-5 tags, user B owns 0-3; B sends 1-5 creates, often reusing or varying A's or B's names | B's create returns 201 when B does not own the trimmed name, whatever A owns, else 400 with a `name` key; A's tags never change; B's tags equal the model |
| PROP-03 | P3-R2, P3-R3 | One user owns 1-5 distinct tags, another user 0-3; 1-5 renames by `PUT` or `PATCH` of an owned tag, often to a variant of an owned or foreign name, or to the tag's own name | The rename returns 400 with a `name` key when the trimmed new name equals another tag the user owns, else 200; the stored names equal the model after every request; the other user's tags never change |

Properties are reported separately from the example rows (D41); they do not enter the requirement-mapping denominators (G2).

## Input domain and exclusions

- Name core: 1-30 characters from Unicode letters, marks, digits, punctuation, symbols, and space separators, not blank after trimming.
- Padding: up to three characters on each side from space, tab, newline, U+00A0, and U+3000.
- Oracle trimming: Python `str.strip()`, the "existing input handling" the specification refers to (Django REST Framework's `CharField`).
- Excluded, from the specification's "Out of scope": blank names and length limits (names stay at most 36 characters, under the 100-character model limit).
- Excluded, outside the property domain: control, surrogate, private-use, and unassigned characters inside a name; the existing input handling rejects some of them (for example NUL) for reasons unrelated to duplicates.

## Settings

`derandomize=True`, `database=None`, `max_examples=50`, `deadline=None`; the "explain" phase is off; health checks `too_slow` and `differing_executors` are suppressed (the second because mutmut reruns tests inside one process, T6). Each example runs in its own rolled-back transaction (`hypothesis.extra.django.TestCase`). Hypothesis 6.170.17 in the evaluator environment (`operator/evaluator-requirements.lock.txt`).

## Dry run before freezing (2026-11-25, disposable copies)

| Tree | Examples (REF-01 to REF-12) | Properties | Time |
| --- | --- | --- | --- |
| Baseline (`main` at `77d8c74`) | 6 failed, 6 passed | 3 failed | about 27 s |
| Operator-written sample fix (`TagSerializer.validate_name`) | 12 passed | 3 passed (50 examples each) | about 3 s |

Shrunk counterexamples on the baseline, identical in the repeat run, each an HTTP 500 from the `unique_together` constraint:

- PROP-01: create `'0'`, then create `'0'` again.
- PROP-02: user B owns `'0'` and creates `'0'`.
- PROP-03: the user owns `'0'` and `'00'`; `PUT` renames `'00'` to `'0'`.

The plan expected PROP-02 to pass on the baseline; it fails because PROP-02 also covers the second user's own duplicates (P3-R1). The property stays as written.

Mutation check of the tooling (T6) on the sample fix, killed by the properties only: 18 killed, 4 survived (`validate_name` mutants 7, 20, 21, 22), 42 without tests outside `validate_name`, 9 s.

Revisions before freezing, all from the dry run: the "explain" phase turned off (it made the baseline log 57,000 lines); the rename target drawn by name instead of database id (stable counterexamples); `differing_executors` suppressed for mutmut.
