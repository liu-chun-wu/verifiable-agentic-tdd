# Specification S2: only the owner can access a note image

Version: 1 (approved by the student 2026-12-26)
Owner: student (human specification owner); drafted by the operator assistant
Starting code revision: `3f409272a3733345f1323feb75945ce65551b63b` (`main` of `NoteGenius-refactored`, after S1)

## User-visible goal

An image attached to a note belongs to the owner of that note. Only that user can see, replace, or delete it. To any other user, another user's image looks exactly like an image that does not exist.

## Background

The endpoint `/api/note-images/` manages images attached to notes. Each image belongs to one note, and the image's owner is the user who owns that note. Requests use multipart form data. The operations are:

| Operation | Request | Body |
| --- | --- | --- |
| List | `GET /api/note-images/` | none |
| Retrieve | `GET /api/note-images/{id}/` | none |
| Upload | `POST /api/note-images/` | `note` (the note `id`) and `image` (an image file) |
| Replace | `PUT /api/note-images/{id}/` | `image` |
| Partial update | `PATCH /api/note-images/{id}/` | `image` (optional) |
| Delete | `DELETE /api/note-images/{id}/` | none |

Responses for one image contain `id`, `image` (the file URL), and `uploaded_at`. A logged-in caller has a session user; a logged-out caller has none.

## Requirements

| ID | Requirement |
| --- | --- |
| S2-R1 | A logged-out caller is refused, as before. Every operation returns HTTP 403 and changes nothing. |
| S2-R2 | The list shows only the session user's images. `GET /api/note-images/` returns HTTP 200 with exactly the images whose note the session user owns, and an empty list when there are none. |
| S2-R3 | The owner keeps full access, as before. For an image the session user owns, retrieve returns HTTP 200 with that image, `PUT` and `PATCH` return HTTP 200 and store the change, and delete returns HTTP 204 and removes the image. |
| S2-R4 | Another user's image cannot be reached. For an image owned by another user, retrieve, `PUT`, `PATCH`, and delete return HTTP 404, and the image is unchanged. |
| S2-R5 | Another user's image looks the same as a missing one. For each operation in S2-R4, the response for another user's image and the response for an `id` that matches no image have the same status and the same body. |
| S2-R6 | Upload keeps its current rules. Uploading to a note the session user owns returns HTTP 201 and attaches the image to that note. Uploading to another user's note or to a note `id` that does not exist returns HTTP 404 and creates no image. Uploading without `note` returns HTTP 400 and creates no image. |

## Definitions

- "The image is unchanged" means that the image still exists, with the same note, the same stored file name, and the same `uploaded_at` as before the request.
- "Changes nothing" means that no image is created, changed, or deleted.
- The 404 response body is DRF's default body for an object that is not found. S2-R5 requires only that it is the same for both cases; its text is not specified.

## Preserved behavior

- Every behavior covered by the existing characterization tests and the S1 tests stays unchanged.
- The `images` field in note responses stays unchanged.
- Deleting a note still deletes its images (the existing `on_delete` rule).

## Out of scope

- Changing which note an image belongs to; the image serializer has no `note` field for updates
- Removing image files from disk when an image is deleted or replaced
- File type and size validation beyond what the `ImageField` already does
- Access to notes, tags, and users; the `user` field of a note (planned for S3)
- The frontend, which only uploads images

## Acceptance criteria

1. Each requirement S2-R1 to S2-R6 has at least one agent test that checks the status, the response, and the stored state.
2. Every test of new behavior fails on the starting revision before any implementation change, and every test of behavior that already works is logged as characterization.
3. The full test suite passes on the frozen candidate.

## Approved clarifications

None yet.
