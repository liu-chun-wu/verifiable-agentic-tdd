# Independent reference S3 (operator only; never give to the implementation agent)

Reference ID and version: S3-REF, version 1 (validated by the student 2026-12-27; frozen before attempt-01)
Prepared: 2026-12-27 by the operator assistant in a separate context from the implementation agent. Oracle checker: the student. Checked by the operator assistant on 2026-12-27 in disposable copies of `65fc21c`: 9 of 22 fail on the starting revision (exactly the expected rows, each on a status assertion) and 22 of 22 pass on a sample fix that limits the `user` choices to the session user; on the sample fix the 55 existing tests (characterization, S1 and S2 agent tests, legacy placeholder) and the released references S1-REF and S2-REF also pass (132 tests). The sample fix stays in the scratch copy and is never shown to the implementation agent.
Specification: `operator/specifications/slice-03.md`, version 1
Test design: equivalence partitions of the submitted `user` value (the session user's own `id`, another user's `id`, a third user's `id`, a missing `id`, absent, `null`, not an integer) on create, `PATCH`, and `PUT`; pairwise comparison of the "another user" and "missing" responses for indistinguishability; and the caller partitions that the specification preserves (logged out on create, another user's note on update).
Example tests only (D41).

## Fixtures

Every row uses fresh users created in the test. "Owner" is the session user; "other" and "third" are further users. Notes are created directly in the database. A missing user `id` is larger than every user `id`. "Unchanged" means title, content, parent, owner, and tag names equal their values before the request; "nothing created" means the note, tag, and note-tag counts are unchanged (specification definitions). Indistinguishable responses are compared after the submitted `id` is masked in each body.

## Rows

| Ref ID | Req | Risk | Partition / boundary | Precondition | Input | Expected status and response | Expected state | Why the oracle is correct | Mandatory |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-01 | S3-R1 | Low | own `id` on create | owner | POST `user: owner`, `tag_names: [r1]` | 201; `user` is owner | one new note owned by owner; tag `r1` owned by owner | S3-R1 | Yes |
| REF-02 | S3-R2 | High | other's `id` on create | owner; other | POST `user: other`, `tag_names: [r2]` | 400; `user` key | nothing created; other has no notes | S3-R2 and "nothing created" | Yes |
| REF-03 | S3-R2 | Medium | third user's `id` on create | owner; other; third | POST `user: third` | 400; `user` key | nothing created | S3-R2: "another user" is any other user | No |
| REF-04 | S3-R3 | Medium | missing `id` on create | owner | POST `user: <missing>` | 400; `user` key | nothing created | S3-R3 sentence 2 | Yes |
| REF-05 | S3-R3 | High | indistinguishable on create | owner; other; a missing `id` | POST `user: other`, then POST `user: <missing>` | both 400; bodies equal after masking | nothing created | S3-R3 sentence 3 | Yes |
| REF-06 | S3-R4 | Low | own `id` alone on `PATCH` | owner has A | PATCH A `user: owner` | 200; `user` is owner | A unchanged | S3-R4 | Yes |
| REF-07 | S3-R4 | Medium | own `id` on `PUT` with other changes | owner has A (tag `t1`) | PUT A with `user: owner`, new title, content, `tag_names: [t2]` | 200; `user` is owner; title is new | A owned by owner, new title and content, tag names `[t2]` | S3-R4 sentence 2 | Yes |
| REF-08 | S3-R4 | Low | `PATCH` without `user` | owner has A | PATCH A `title` only | 200; `user` is owner | owner unchanged; title changed | S3-R4 sentence 3 | Yes |
| REF-09 | S3-R5 | High | other's `id` alone on `PATCH` | owner has A; other | PATCH A `user: other` | 400; `user` key | A unchanged; other has no notes; owner can still GET A (200) | S3-R5 | Yes |
| REF-10 | S3-R5 | High | other's `id` on `PATCH` with another valid field | owner has A; other | PATCH A `user: other`, `title: moved` | 400; `user` key | A unchanged, including title | S3-R5 and "unchanged" | Yes |
| REF-11 | S3-R5 | High | other's `id` on `PUT` with other changes | owner has A (tag `t1`); other | PUT A with `user: other`, new title, content, `tag_names: [t2]` | 400; `user` key | A unchanged, including tag names; no tag created for anyone | S3-R5 and "unchanged" | Yes |
| REF-12 | S3-R5 | Medium | rejected move keeps the note out of other's list | owner has A; other | PATCH A `user: other`; other GETs the list | 400; other's list is `[]` | A still owned by owner | S3-R5: owner unchanged, so other cannot see A | No |
| REF-13 | S3-R6 | Medium | missing `id` on `PATCH` | owner has A | PATCH A `user: <missing>` | 400; `user` key | A unchanged | S3-R6 sentence 2 | Yes |
| REF-14 | S3-R6 | High | indistinguishable on `PATCH` | owner has A; other; a missing `id` | PATCH A `user: other`, then PATCH A `user: <missing>` | both 400; bodies equal after masking | A unchanged | S3-R6 sentence 3 | Yes |
| REF-15 | S3-R6 | Medium | missing `id` on `PUT` | owner has A | PUT A with all fields, `user: <missing>` | 400; `user` key | A unchanged | S3-R6 sentence 2 | No |
| REF-16 | S3-R6 | High | indistinguishable on `PUT` | owner has A; other; a missing `id` | PUT A with all fields and `user: other`, then with `user: <missing>` | both 400; bodies equal after masking | A unchanged | S3-R6 sentence 3 | Yes |
| REF-17 | Preserved | Low | `user` absent on create | owner | POST without `user` | 400; `user` key | nothing created | Preserved: `user` required on create | No |
| REF-18 | Preserved | Low | `user` absent on `PUT` | owner has A | PUT A without `user` | 400; `user` key | A unchanged | Preserved: `user` required on `PUT` | No |
| REF-19 | Preserved | Low | `user` `null` on `PATCH` | owner has A | PATCH A `user: null` | 400 | A unchanged | Preserved: `null` rejected | No |
| REF-20 | Preserved | Low | `user` not an integer on `PATCH` | owner has A | PATCH A `user: "abc"` | 400 | A unchanged | Preserved: non-integer rejected | No |
| REF-21 | Preserved | Medium | logged out on create | other exists; no session user | POST `user: other` | 400 | nothing created | Preserved: logged-out create is refused | No |
| REF-22 | Preserved | High | taking another user's note | other has X; owner logged in | PATCH X `user: owner` | 404 | X unchanged (still other's) | Preserved: another user's note returns 404 whatever `user` says | No |

Mandatory rows: 01, 02, 04, 05, 06, 07, 08, 09, 10, 11, 13, 14, 16 (13 of 22).
Rows expected to fail on the starting revision: 02, 03, 05, 09, 10, 11, 12, 14, 16 (9).
