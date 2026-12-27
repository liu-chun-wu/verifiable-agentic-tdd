# Specification S3: the owner of a note stays the session user

Version: 1 (approved by the student 2026-12-27)
Owner: student (human specification owner); drafted by the operator assistant
Starting code revision: `65fc21c479642b97802b7f83bd2116880964e34f` (`main` of `NoteGenius-refactored`, after S2)

## User-visible goal

A note always belongs to the user who created it. A write request can name only the session user as the owner of a note. To the caller, naming another user as the owner looks exactly like naming a user that does not exist.

## Background

`POST /api/notes/` creates a note. `PUT` and `PATCH /api/notes/{id}/` update a note the session user owns. Every note response contains `user`, the `id` of the note's owner.

The request field `user` holds a user `id`. A create request must include `user`, `title`, `content`, and `tag_names`; a `PUT` request must include every required field, including `user`; a `PATCH` request may include any subset of fields. The frontend always sends the session user's own `id` as `user`.

On the starting revision, the server handles `user` differently on create and on update. On create it ignores the submitted `user` and stores the session user as the owner. On update it stores the submitted `user`, so a `PATCH` with another user's `id` moves the note to that user, and the caller then gets HTTP 404 for the note.

## Requirements

| ID | Requirement |
| --- | --- |
| S3-R1 | Creating a note with the session user's own `id` keeps working as before. `POST` with `user` equal to the session user's `id` returns HTTP 201 with `user` equal to that `id`, and the stored note belongs to the session user. |
| S3-R2 | Creating a note for another user is rejected. `POST` with `user` set to the `id` of another user returns HTTP 400 with a `user` key in the response body, and nothing is created. |
| S3-R3 | Creating a note for a user that does not exist is rejected, as before, and looks the same as S3-R2. `POST` with a `user` that matches no user returns HTTP 400 with a `user` key, and nothing is created. The responses for S3-R2 and S3-R3 are indistinguishable: they have the same status, the same keys, and the same error message apart from the submitted `id` value. |
| S3-R4 | Updating a note with the session user's own `id` keeps working as before. `PUT` or `PATCH` with `user` equal to the session user's `id` returns HTTP 200 with `user` equal to that `id`, stores the other submitted changes, and keeps the owner. A `PATCH` without a `user` key also keeps the owner. |
| S3-R5 | Moving a note to another user is rejected. `PUT` or `PATCH` with `user` set to the `id` of another user returns HTTP 400 with a `user` key, and the note is unchanged. |
| S3-R6 | Updating a note with a user that does not exist is rejected, as before, and looks the same as S3-R5. `PUT` or `PATCH` with a `user` that matches no user returns HTTP 400 with a `user` key, and the note is unchanged. The responses for S3-R5 and S3-R6 are indistinguishable in the sense of S3-R3. |

## Definitions

- "Another user" is any existing user other than the session user.
- "Nothing is created" means that no note, tag, or note-tag link is created.
- "The note is unchanged" means that its title, content, parent, owner, and tag links keep their values from before the request, even when the request also contained other valid fields.
- An update reaches only notes the session user owns, so on update the session user's own `id` is also the note owner's `id`.
- The error message text is not specified, apart from the indistinguishability rules in S3-R3 and S3-R6.

## Preserved behavior

- Every behavior covered by the existing characterization tests, the S1 tests, and the S2 tests stays unchanged.
- `user` stays required on create and on `PUT`: a request without it returns HTTP 400 and changes nothing.
- A `user` that is `null` or not an integer still returns HTTP 400 and changes nothing.
- A create request without a session user still returns HTTP 400 and creates nothing; its response body is not specified.
- Retrieving, updating, or deleting another user's note still returns HTTP 404 and changes nothing, whatever `user` the request contains.
- Response fields and the `tags`, `tag_names`, and `parent` behavior stay unchanged.

## Out of scope

- A feature for handing a note to another user on purpose
- The `/api/users/` endpoint, which has its own access defects (recorded in D51)
- Tags, note images, and the `/media/` file URLs (S2 limitation L1)
- Notes stored before this change
- The frontend, which already sends the session user's own `id`

## Acceptance criteria

1. Each requirement S3-R1 to S3-R6 has at least one agent test that checks the status, the response, and the stored state.
2. Every test of new behavior fails on the starting revision before any implementation change, and every test of behavior that already works is logged as characterization.
3. The full test suite passes on the frozen candidate.

## Approved clarifications

None yet.
