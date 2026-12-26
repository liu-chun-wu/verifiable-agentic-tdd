# Specification S1: validate the parent note on note writes

Version: 1 (approved by the student 2026-12-26)
Owner: student (human specification owner); drafted by the operator assistant
Starting code revision: `00e1c164156a1523f65cdaac9757a58d1d66f239` (`main` of `NoteGenius-refactored`)

## User-visible goal

Each note may have one parent note, which places it under that note. Parent links stay inside one user's notes and always form a tree: a user can only place a note under one of their own notes, and no note can end up as its own ancestor.

## Background

`POST /api/notes/` creates a note owned by the session user. `PUT` and `PATCH /api/notes/{id}/` update a note the session user owns. The optional `parent` field holds the `id` of another note, or `null` for no parent. Responses return `parent` as that `id` or `null`.

The other request fields keep their existing rules. A create request must include `user`, `title`, `content`, and `tag_names`, and the server replaces `user` with the session user. A `PUT` request must include every required field. A `PATCH` request may include only `parent`.

## Requirements

| ID | Requirement |
| --- | --- |
| S1-R1 | A note without a parent keeps working as before. Creating a note with `parent` absent or `null` returns HTTP 201 with `parent` equal to `null`. Updating a note (`PUT` or `PATCH`) with `parent` equal to `null` returns HTTP 200 and removes its parent. A `PATCH` without a `parent` key leaves the parent unchanged. |
| S1-R2 | A parent the session user owns keeps working as before. Creating a note with `parent` set to the `id` of a note the session user owns returns HTTP 201 and stores that parent. Updating a note with such a `parent` returns HTTP 200 and stores it, unless S1-R5 or S1-R6 rejects it. |
| S1-R3 | A parent owned by another user is rejected. Creating a note with `parent` set to the `id` of another user's note returns HTTP 400 with a `parent` key in the response body, and no note is created. Updating a note with such a `parent` returns HTTP 400 with a `parent` key, and the note is unchanged. |
| S1-R4 | A parent that does not exist is rejected, as before, and looks the same as S1-R3. A `parent` that matches no note returns HTTP 400 with a `parent` key and changes nothing. The responses for S1-R3 and S1-R4 are indistinguishable: they have the same status, the same keys, and the same error message apart from the submitted `id` value. |
| S1-R5 | A note cannot be its own parent. Updating a note with `parent` set to its own `id` returns HTTP 400 with a `parent` key, and the note is unchanged. |
| S1-R6 | A note cannot be placed under one of its descendants. A descendant is a note that reaches the updated note by following `parent` links upward any number of steps: a child, a grandchild, and so on. Updating a note with `parent` set to one of its descendants returns HTTP 400 with a `parent` key, and the note is unchanged. |

## Definitions

- "The note is unchanged" means that its title, content, parent, owner, and tag links keep their values from before the request, even when the request also contained other valid fields.
- The rules apply to the `parent` value in the request. A request without a `parent` key does not check the note's stored parent.
- A loop is possible only on update, because a new note has no descendants.
- The error message text is not specified, apart from the S1-R4 rule that S1-R3 and S1-R4 messages differ only in the submitted `id`.

## Preserved behavior

- Every behavior covered by the existing characterization tests stays unchanged.
- Response fields, status codes for valid writes, and the `tags` and `tag_names` behavior stay unchanged.
- Deleting a parent note still clears the `parent` of its children (the existing `on_delete` rule).

## Out of scope

- The `user` field on update and any other ownership change of a note (planned for S2)
- Access to other users' notes for reading, updating, or deleting, and requests without a session user
- Links stored before this change, such as existing cross-user parents or loops
- Limits on tree depth or on the number of children
- Title, content, and `tag_names` validation
- The frontend, which does not use `parent`

## Acceptance criteria

1. Each requirement S1-R1 to S1-R6 has at least one agent test that checks the status, the response, and the stored state.
2. Every test of new behavior fails on the starting revision before any implementation change, and every test of behavior that already works is logged as characterization.
3. The full test suite passes on the frozen candidate.

## Approved clarifications

None yet.
