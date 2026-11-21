# Specification PILOT-03: reject duplicate tag names on the tag endpoints

Version: 1 (approved by the student 2026-11-21)
Owner: student (human specification owner)
Scope: disposable ECC pilot; excluded from formal metrics

## Background

`POST /api/tags/` creates a tag owned by the session user. `PUT` and `PATCH /api/tags/{id}/` rename a tag the session user owns. Requests and responses use the fields `id` and `name`. Each user may own at most one tag with a given name.

## Requirements

| ID | Requirement |
| --- | --- |
| P3-R1 | Creating a tag whose name equals the name of a tag the session user already owns returns HTTP 400. The response body contains a `name` key. No tag is created. |
| P3-R2 | Updating an owned tag (`PUT` or `PATCH`) to a name equal to the name of another tag the session user owns returns HTTP 400. The response body contains a `name` key. Both tags keep their names. |
| P3-R3 | Writes without such a conflict keep working as before. Creating a tag succeeds with HTTP 201 when the session user owns no tag with that name, even if another user does. Updating a tag succeeds with HTTP 200 when the new name is its own current name or a name the session user does not own yet. |

## Definitions

- Two names are duplicates when they are equal after the API's existing input handling, which trims leading and trailing whitespace. Comparison is case-sensitive: `Work` and `work` are distinct.
- Only tags owned by the session user count. A tag of another user never makes a name a duplicate.
- The error message text is not specified; only the `name` key is required.

## Out of scope

- Tag deletion
- Access to other users' tags (ownership and authorization rules)
- `tag_names` on the note endpoints (specification PILOT-01)
- Case-insensitive duplicates and MySQL collation behavior
- Tag name length limits and blank names
