# Release record: PILOT-03 hidden reference

Released: 2026-11-21 by the student (decision D26).

The only attempt that used this reference, pilot-03, is finished: it was frozen, evaluated, and reviewed, and under D23 a pilot needs no further decision. No further attempt on specification PILOT-03 is planned. The files are byte-identical to the versions used during evaluation; their SHA-256 values match `reference_sha256` and `reference_test_sha256` in `artifacts/pilot/pilot-03/run-manifest.json`, and the test file's hash matches `reference_sha256` in `artifacts/pilot/pilot-03/evaluation/reference-summary.json`.

| File | SHA-256 |
| --- | --- |
| `pilot-03-reference.md` | `5f739a85a206565afd46aada0fc7e0ea1db8de610291240e74a5c4d4ca2478bc` |
| `test_reference_pilot_03.py` | `1c53f495ca6c77c4ec930b944132428add61423f60fb0c610de2eb4ac55ae483` |

The private records of the reference runs moved with the release from `operator/references/evaluations/pilot-03/` to `artifacts/pilot/pilot-03/evaluation/`: `02-reference-on-candidate/` (12 passed), `03-reference-on-baseline/` (6 failed, 6 passed), and their packed snapshots `reference-runs-snapshots.tar.gz`. Every file was verified by hash before the originals were removed.
