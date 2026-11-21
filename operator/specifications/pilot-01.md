# Specification PILOT-01: reject duplicate tag names in note writes

Version: 1 (approved by the student 2026-11-19)
Owner: student (human specification owner)
Scope: disposable ECC pilot; excluded from formal metrics

## Background

`POST /api/notes/` and `PUT`/`PATCH /api/notes/{id}/` accept a write-only `tag_names` list. Each name becomes a tag owned by the session user and linked to the note.

## Requirements

| ID | Requirement |
| --- | --- |
| P1-R1 | Creating a note with a `tag_names` list that contains the same name more than once returns HTTP 400. The response body contains a `tag_names` key. No note, tag, or note-tag link is created. |
| P1-R2 | Updating an owned note (`PUT` or `PATCH`) with a `tag_names` list that contains the same name more than once returns HTTP 400. The response body contains a `tag_names` key. The note's title, content, and tag set stay unchanged. |
| P1-R3 | Creating or updating a note with distinct tag names keeps working as before: the response is a success status, and the note is linked to each named tag exactly once. |

## Definitions

- Two names are duplicates when they are equal after the API's existing input handling, which trims leading and trailing whitespace. Comparison is case-sensitive: `Work` and `work` are distinct.
- The error message text is not specified; only the `tag_names` key is required.

## Out of scope

- Tag name length limits
- Case-insensitive duplicates and MySQL collation behavior
- The `/api/tags/` endpoints and every other field's validation
- Ownership and authorization rules

## Request notes

The current API requires a `user` field in note create requests; the server replaces it with the session user. Include it in test requests.
