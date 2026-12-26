# Independent reference S1 (operator only; never give to the implementation agent)

Reference ID and version: S1-REF, version 1 (draft, awaiting the student's validation)
Prepared: 2026-12-26 by the operator assistant in a separate context from the implementation agent. Oracle checker: the student. Checked by the operator assistant on 2026-12-26 in disposable copies of `00e1c16`: 13 of 27 fail on the starting revision (exactly the expected rows) and 27 of 27 pass on a sample fix that restricts the `parent` choices to the session user's notes and walks up from the requested parent; the 3 existing tests also pass on the sample fix. The sample fix stays in the scratch copy and is never shown to the implementation agent.
Specification: `operator/specifications/slice-01.md`, version 1
Test design: equivalence partitions of the `parent` value (absent, `null`, own note, another user's note, missing `id`, the note itself, a descendant, a non-descendant) and boundary values of loop length (1, 2, 3, and 4 notes) on create, `PATCH`, and `PUT`.
Example tests only (D41).

## Fixtures

Every row uses fresh users created in the test. "Owner" is the session user; "other" is a second user. Notes are created directly in the database; `A ← B` means B's parent is A. "Unchanged" means title, content, parent, owner, and tag names equal their values before the request (specification definition).

## Rows

| Ref ID | Req | Risk | Partition / boundary | Precondition | Input | Expected status and response | Expected state | Why the oracle is correct | Mandatory |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-01 | S1-R1 | Low | `parent` absent | owner, no notes | POST without `parent` | 201; `parent` is `null` | one new note, owner's, no parent | S1-R1 sentence 2 | Yes |
| REF-02 | S1-R1 | Low | `parent` `null` | owner, no notes | POST `parent: null` | 201; `parent` is `null` | one new note, no parent | S1-R1 sentence 2 | Yes |
| REF-03 | S1-R2 | Medium | own top-level note | owner has A | POST `parent: A` | 201; `parent` is A | new note stored under A | S1-R2 sentence 2 | Yes |
| REF-04 | S1-R2 | Medium | own note that itself has a parent | owner has A ← B | POST `parent: B` | 201; `parent` is B | new note stored under B | S1-R2; depth is unlimited (out of scope lists no limit) | No |
| REF-05 | S1-R3 | High | another user's note on create | other has X | POST `parent: X` | 400; `parent` key | note count unchanged; X unchanged | S1-R3 sentence 2 | Yes |
| REF-06 | S1-R4 | Medium | missing `id` on create | owner; `id` larger than every note `id` | POST `parent: <missing>` | 400; `parent` key | note count unchanged | S1-R4 sentence 2 | Yes |
| REF-07 | S1-R4 | High | indistinguishable on create | other has X; a missing `id` | POST `parent: X`, then POST `parent: <missing>` | both 400; same keys; bodies equal after the submitted `id` is masked in each | note count unchanged | S1-R4 sentence 3 | Yes |
| REF-08 | S1-R3 | High | another user's note on `PATCH` | owner has A; other has X | PATCH A `parent: X` | 400; `parent` key | A unchanged; X unchanged | S1-R3 sentence 3 | Yes |
| REF-09 | S1-R3 | High | another user's note on `PUT` with other valid fields | owner has A (tag `t1`); other has X | PUT A with new title, content, `tag_names: [t2]`, `parent: X` | 400; `parent` key | A unchanged, including title and tag names | S1-R3 and the definition of "unchanged" | Yes |
| REF-10 | S1-R4 | Medium | missing `id` on `PATCH` | owner has A | PATCH A `parent: <missing>` | 400; `parent` key | A unchanged | S1-R4 sentence 2 | Yes |
| REF-11 | S1-R4 | High | indistinguishable on `PATCH` | owner has A; other has X; a missing `id` | PATCH A `parent: X`, then PATCH A `parent: <missing>` | both 400; bodies equal after masking | A unchanged | S1-R4 sentence 3 | Yes |
| REF-12 | S1-R5 | High | self, loop length 1, top-level note | owner has A | PATCH A `parent: A` | 400; `parent` key | A unchanged (no parent) | S1-R5 | Yes |
| REF-13 | S1-R5 | Medium | self on `PUT` with other valid fields | owner has A | PUT A with new title, `parent: A` | 400; `parent` key | A unchanged, including title | S1-R5 and "unchanged" | Yes |
| REF-14 | S1-R5 | Medium | self when the note already has a parent | owner has P ← A | PATCH A `parent: A` | 400; `parent` key | A still under P | S1-R5 | No |
| REF-15 | S1-R6 | High | child, loop length 2 | owner has A ← B | PATCH A `parent: B` | 400; `parent` key | A has no parent; B still under A | S1-R6 (a child is a descendant) | Yes |
| REF-16 | S1-R6 | High | grandchild, loop length 3 | owner has A ← B ← C | PATCH A `parent: C` | 400; `parent` key | A, B, C unchanged | S1-R6 (a grandchild is a descendant) | Yes |
| REF-17 | S1-R6 | Medium | great-grandchild, loop length 4 | owner has A ← B ← C ← D | PATCH A `parent: D` | 400; `parent` key | all four unchanged | S1-R6 "any number of steps" | Yes |
| REF-18 | S1-R6 | Medium | descendant of a middle note | owner has A ← B ← C | PATCH B `parent: C` | 400; `parent` key | A, B, C unchanged | S1-R6 applies to any updated note, not only roots | No |
| REF-19 | S1-R6 | Medium | descendant on `PUT` | owner has A ← B | PUT A with all fields, `parent: B` | 400; `parent` key | A unchanged | S1-R6 for `PUT` | No |
| REF-20 | S1-R2 | High | sibling (not a descendant) | owner has A ← B, A ← C | PATCH B `parent: C` | 200; `parent` is C | B under C | S1-R2: own note, and C does not reach B upward | Yes |
| REF-21 | S1-R2 | High | ancestor two levels up (not a descendant) | owner has A ← B ← C | PATCH C `parent: A` | 200; `parent` is A | C under A; B still under A | S1-R2: A does not reach C upward | Yes |
| REF-22 | S1-R2 | Medium | unrelated own note on `PUT` | owner has A and E | PUT A with all fields, `parent: E` | 200; `parent` is E | A under E | S1-R2 sentence 3 | No |
| REF-23 | S1-R2 | Low | the current parent again | owner has P ← A | PATCH A `parent: P` | 200; `parent` is P | A still under P | S1-R2: P is owned and not a descendant | No |
| REF-24 | S1-R1 | Medium | `null` removes the parent | owner has P ← A | PATCH A `parent: null` | 200; `parent` is `null` | A has no parent | S1-R1 sentence 3 | Yes |
| REF-25 | S1-R1 | Medium | `PATCH` without `parent` | owner has P ← A | PATCH A `title` only | 200; `parent` is P | A still under P; title changed | S1-R1 sentence 4 | Yes |
| REF-26 | S1-R1 | Low | stored cross-user parent not checked | owner has A stored under other's X (database setup) | PATCH A `title` only | 200 | title changed; parent still X | Definition: a request without `parent` does not check the stored parent | No |
| REF-27 | Preserved | Low | deleting a parent | owner has A ← B | DELETE A | 204 | B exists with no parent | Preserved behavior: `on_delete` clears children | No |

Mandatory: 19 rows (REF-01 to REF-03, REF-05 to REF-13, REF-15 to REF-17, REF-20, REF-21, REF-24, REF-25). The other 8 rows strengthen partition and boundary coverage; report them separately.

Expected on the starting revision `00e1c16`: the S1-R3, S1-R4 (indistinguishable), S1-R5, and S1-R6 rows fail (REF-05, 07, 08, 09, 11 to 19); the other rows pass.
