# Independent reference S2 (operator only; never give to the implementation agent)

Reference ID and version: S2-REF, version 1 (validated by the student 2026-12-26; frozen before attempt-01)
Prepared: 2026-12-26 by the operator assistant in a separate context from the implementation agent. Oracle checker: the student. Checked by the operator assistant on 2026-12-26 in disposable copies of `3f40927`: 11 of 28 fail on the starting revision (exactly the expected rows, each on a status or list assertion) and 28 of 28 pass on a sample fix that limits the image queryset to images of the session user's notes; the 28 existing tests (characterization, S1 agent tests, legacy placeholder) also pass on the sample fix. The sample fix stays in the scratch copy and is never shown to the implementation agent.
Specification: `operator/specifications/slice-02.md`, version 1
Test design: a decision table of caller (logged out, owner, another user) against operation (list, retrieve, upload, `PUT`, `PATCH`, delete), plus equivalence partitions of the target (own image, another user's image, missing `id`; own note, another user's note, missing note, no note) and the list boundary (several own images on several notes, no own images).
Example tests only (D41).

## Fixtures

Every row uses fresh users created in the test. "Owner" owns the note that the image belongs to; "other" is a second logged-in user. Notes and images are created directly in the database, with a 2×2 PNG; `MEDIA_ROOT` points at a temporary directory. "Unchanged" means that the image still exists with the same note, stored file name, and `uploaded_at` (specification definition).

## Decision table

| Caller \ operation | List | Retrieve | Upload | `PUT` | `PATCH` | Delete |
| --- | --- | --- | --- | --- | --- | --- |
| Logged out | 403 (REF-01) | 403 (REF-02) | 403 (REF-03) | 403 (REF-04) | 403 (REF-05) | 403 (REF-06) |
| Owner | own images only (REF-07, 09) | 200 (REF-10) | 201 (REF-23) | 200 (REF-12) | 200 (REF-11) | 204 (REF-13) |
| Another user | own images only, possibly none (REF-07, 08) | 404 (REF-14) | 404 (REF-24) | 404 (REF-16) | 404 (REF-15, 18) | 404 (REF-17) |
| Missing `id` vs another user's image | — | same (REF-19) | — | same (REF-21) | same (REF-20) | same (REF-22) |

## Rows

| Ref ID | Req | Risk | Partition / boundary | Precondition | Input | Expected status and response | Expected state | Why the oracle is correct | Mandatory |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-01 | S2-R1 | Medium | logged out, list | owner has one image | GET list without session | 403; no image data | nothing changed | S2-R1 | Yes |
| REF-02 | S2-R1 | Medium | logged out, retrieve | owner has image I | GET I without session | 403; no `image` key | nothing changed | S2-R1 | Yes |
| REF-03 | S2-R1 | Medium | logged out, upload | owner has note N | POST `note: N` with a file, no session | 403 | no image created | S2-R1 and "changes nothing" | Yes |
| REF-04 | S2-R1 | Low | logged out, `PUT` | owner has image I | PUT I with a file, no session | 403 | I unchanged | S2-R1 | No |
| REF-05 | S2-R1 | Medium | logged out, `PATCH` | owner has image I | PATCH I with a file, no session | 403 | I unchanged | S2-R1 | Yes |
| REF-06 | S2-R1 | Medium | logged out, delete | owner has image I | DELETE I, no session | 403 | I unchanged | S2-R1 | Yes |
| REF-07 | S2-R2 | High | several own images on several notes; other user has images | owner has 2 images on note A and 1 on note B; other has 1 | owner GETs list | 200; exactly the owner's 3 ids | none | S2-R2 "exactly" | Yes |
| REF-08 | S2-R2 | High | user with no images while others have some | other has a note without images; owner has 1 image | other GETs list | 200; `[]` | none | S2-R2 "an empty list when there are none" | Yes |
| REF-09 | S2-R2 | Low | list item fields | owner has image I | owner GETs list | 200; one item with keys `id`, `image`, `uploaded_at` | none | Background and preserved response fields | No |
| REF-10 | S2-R3 | Medium | owner, retrieve | owner has image I | owner GETs I | 200; `id` is I; `image` URL ends with the stored file name | none | S2-R3 | Yes |
| REF-11 | S2-R3 | Medium | owner, `PATCH` with a file | owner has image I | owner PATCHes I with `replaced.png` | 200 | stored file name changed and contains `replaced`; note unchanged | S2-R3 "store the change" | Yes |
| REF-12 | S2-R3 | Low | owner, `PUT` | owner has image I | owner PUTs I with `put.png` | 200 | stored file name changed and contains `put` | S2-R3 | No |
| REF-13 | S2-R3 | Medium | owner, delete | owner has image I | owner DELETEs I | 204 | I no longer exists | S2-R3 | Yes |
| REF-14 | S2-R4 | High | another user's image, retrieve | owner has I; other logged in | other GETs I | 404; no `image` key | none | S2-R4 | Yes |
| REF-15 | S2-R4 | High | another user's image, `PATCH` with a file | owner has I | other PATCHes I with a file | 404 | I unchanged | S2-R4 | Yes |
| REF-16 | S2-R4 | High | another user's image, `PUT` | owner has I | other PUTs I with a file | 404 | I unchanged | S2-R4 | Yes |
| REF-17 | S2-R4 | High | another user's image, delete | owner has I | other DELETEs I | 404 | I unchanged (still exists) | S2-R4 | Yes |
| REF-18 | S2-R4 | Medium | another user's image, empty `PATCH`, caller has own images | owner has I; other has its own image | other PATCHes I with no fields | 404 | I unchanged | S2-R4: the 404 does not depend on the body or on the caller having images | No |
| REF-19 | S2-R5 | High | indistinguishable, retrieve | owner has I; a missing `id` | other GETs I, then GETs the missing `id` | both 404; identical bodies | none | S2-R5 | Yes |
| REF-20 | S2-R5 | High | indistinguishable, `PATCH` | as REF-19 | other PATCHes both with a file | both 404; identical bodies | I unchanged | S2-R5 | Yes |
| REF-21 | S2-R5 | Medium | indistinguishable, `PUT` | as REF-19 | other PUTs both with a file | both 404; identical bodies | I unchanged | S2-R5 | No |
| REF-22 | S2-R5 | High | indistinguishable, delete | as REF-19 | other DELETEs both | both 404; identical bodies | I unchanged | S2-R5 | Yes |
| REF-23 | S2-R6 | Medium | owner uploads to own note | owner has note N | owner POSTs `note: N` with a file | 201 | one image, attached to N | S2-R6 sentence 2 | Yes |
| REF-24 | S2-R6 | High | upload to another user's note | owner has note N; other logged in | other POSTs `note: N` with a file | 404 | no image created | S2-R6 sentence 3 | Yes |
| REF-25 | S2-R6 | Low | upload to a missing note | owner logged in | owner POSTs a missing note `id` | 404 | no image created | S2-R6 sentence 3 | No |
| REF-26 | S2-R6 | Low | upload without `note` | owner logged in | owner POSTs only a file | 400 | no image created | S2-R6 sentence 4 | No |
| REF-27 | Preserved | Low | note response `images` | owner has note N with image I | owner GETs note N | 200; `images` ids are `[I]` | none | Preserved behavior | No |
| REF-28 | Preserved | Low | note delete cascades | owner has note N with image I | owner DELETEs note N | 204 | I no longer exists | Preserved behavior (`on_delete`) | No |

Mandatory rows: 01, 02, 03, 05, 06, 07, 08, 10, 11, 13, 14, 15, 16, 17, 19, 20, 22, 23, 24 (19 of 28).
Rows expected to fail on the starting revision: 07, 08, 14 to 22 (11).
