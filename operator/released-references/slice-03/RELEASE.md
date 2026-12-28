# Release record: S3 reference (S3-REF v1)

Released: 2026-12-28 by the student (decision D54).

The reference was written from specification S3 v1 (`operator/specifications/slice-03.md`) before S3 attempt-01 started (D53), and the agent could not read it (D11). Attempt-01 was accepted (`artifacts/slice-03/attempt-01/human-review.md`) and PR [NoteGenius-refactored#16](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/16) was merged into `main` as merge commit `3905a292fe80ad1a456398971d9b90bc8b8397a3`, so no further attempt uses this reference. The files are byte-identical to the versions used during evaluation; their SHA-256 values match `reference_sha256` and `reference_test_sha256` in `artifacts/slice-03/attempt-01/run-manifest.json`.

| File | SHA-256 |
| --- | --- |
| `slice-03-reference.md` | `4803a909052b042a9911d4be3ec6d27be82006b3b1076ea90668e6858de6e808` |
| `test_reference_slice_03.py` | `087fe82d80488100453cdd2434c2b3b2609bb1ee451b6e4be999510865bf8da8` |

The reference has 22 example rows (REF-01 to REF-22), 13 of them mandatory; it has no property tests. Paths inside the files still name `operator/references/slice-03/`, where they lived before the release; the files are kept unchanged.

The private records of the reference runs moved with the release from `operator/references/evaluations/slice-03-attempt-01/` to `artifacts/slice-03/attempt-01/evaluation/`: `02-reference-on-candidate/` (22 passed), `03-reference-on-baseline/` (9 failed, 13 passed), and the packed snapshots `snapshots.tar.gz`, renamed `reference-runs-snapshots.tar.gz` as for S1 and S2. Every file was verified by hash before the originals were removed. The `private_records` field in `reference-summary.json` still names the old location.
