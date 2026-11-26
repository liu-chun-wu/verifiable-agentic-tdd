# Release record: PILOT-05 property reference

Released: 2026-11-26 by the student (decision D47).

The property reference was written from specification PILOT-03 v1 for pilot-05 (D43) and reused unchanged by pilot-06 (D46). Both attempts are finished and decided (D44, D47), and no further attempt on specification PILOT-03 is planned. The files are byte-identical to the versions used during evaluation; their SHA-256 values match `property_reference_sha256` and `property_test_sha256` in `artifacts/pilot/pilot-05/run-manifest.json` and `artifacts/pilot/pilot-06/run-manifest.json`. The example reference used with it is the earlier release `operator/released-references/pilot-03/`.

| File | SHA-256 |
| --- | --- |
| `pilot-05-properties.md` | `0c58511b7bf91f81d79ffbefef013844c19fced8eacf4242b500070a79851720` |
| `test_properties_pilot_05.py` | `ed980fc436dbe95aae375eeedd6315d28575fe8674c858ef113273c7d3efe348` |

The properties run only in the evaluator environment (`operator/evaluator-requirements.lock.txt`, D41). Paths inside the files still name `operator/references/pilot-05/`, where they lived before the release; the files are kept unchanged.

The private records of the reference runs moved with the release from `operator/references/evaluations/pilot-05/` and `operator/references/evaluations/pilot-06/` to each attempt's `evaluation/` folder: runs `02`, `03`, `02p`, and `03p` with their `-repeat` runs, `counterexamples.json`, and the packed snapshots `reference-runs-snapshots.tar.gz`; for pilot-05 also the reference mutation check `08-mutation-examples/` and `08-mutation-properties/`. Every file was verified by hash before the originals were removed. The `private_records` field in each `reference-summary.json` still names the old location, as for pilot-04.
