# Release record: S2 reference (S2-REF v1)

Released: 2026-12-26 by the student (decision D52).

The reference was written from specification S2 v1 (`operator/specifications/slice-02.md`) before S2 attempt-01 started (D51), and the agent could not read it (D11). Attempt-01 was accepted (`artifacts/slice-02/attempt-01/human-review.md`) and PR [NoteGenius-refactored#14](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/14) was merged into `main` as merge commit `65fc21c479642b97802b7f83bd2116880964e34f`, so no further attempt uses this reference. The files are byte-identical to the versions used during evaluation; their SHA-256 values match `reference_sha256` and `reference_test_sha256` in `artifacts/slice-02/attempt-01/run-manifest.json`.

| File | SHA-256 |
| --- | --- |
| `slice-02-reference.md` | `eeaf7319dc2248db5e7f660182255ff243407f04665f367f892c8e79d76a84f8` |
| `test_reference_slice_02.py` | `e7b55cac428e61dcbc7fcfdaa8092ce166ea6272dd3080f644bddcba3d1a95b5` |

The reference has 28 example rows (REF-01 to REF-28), 19 of them mandatory; it has no property tests. Paths inside the files still name `operator/references/slice-02/`, where they lived before the release; the files are kept unchanged.

The private records of the reference runs moved with the release from `operator/references/evaluations/slice-02-attempt-01/` to `artifacts/slice-02/attempt-01/evaluation/`: `02-reference-on-candidate/` (28 passed), `03-reference-on-baseline/` (11 failed, 17 passed), and the packed snapshots `snapshots.tar.gz`, renamed `reference-runs-snapshots.tar.gz` as for S1. Every file was verified by hash before the originals were removed. The `private_records` field in `reference-summary.json` still names the old location.
