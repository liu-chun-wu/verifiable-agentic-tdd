# Release record: S1 reference (S1-REF v1)

Released: 2026-12-26 by the student (decision D50).

The reference was written from specification S1 v1 (`operator/specifications/slice-01.md`) before S1 attempt-01 started (D49), and the agent could not read it (D11). Attempt-01 was accepted and PR [NoteGenius-refactored#12](https://github.com/liu-chun-wu/NoteGenius-refactored/pull/12) was merged into `main` as merge commit `3f409272a3733345f1323feb75945ce65551b63b`, so no further attempt uses this reference. The files are byte-identical to the versions used during evaluation; their SHA-256 values match `reference_sha256` and `reference_test_sha256` in `artifacts/slice-01/attempt-01/run-manifest.json`.

| File | SHA-256 |
| --- | --- |
| `slice-01-reference.md` | `1a9e000cbc73b184f10d28238824d45bbc16de6b04bd1b1205fc38ce2600359a` |
| `test_reference_slice_01.py` | `ef8ddf4a9dfcbb5c4540d1562df030dd1be730df0d39947accc317d328685458` |

The reference has 27 example rows (REF-01 to REF-27), 19 of them mandatory; it has no property tests. Paths inside the files still name `operator/references/slice-01/`, where they lived before the release; the files are kept unchanged.

The private records of the reference runs moved with the release from `operator/references/evaluations/attempt-01/` to `artifacts/slice-01/attempt-01/evaluation/`: `02-reference-on-candidate/` (27 passed), `03-reference-on-baseline/` (13 failed, 14 passed), and the packed snapshots `snapshots.tar.gz`, renamed `reference-runs-snapshots.tar.gz` as for the pilots. Every file was verified by hash before the originals were removed. The `private_records` field in `reference-summary.json` still names the old location. That location used the attempt name alone, which would have collided with S2 attempt-01; `operator/evaluate-attempt.sh` now names private records `<slice>-<attempt>` (D50).
