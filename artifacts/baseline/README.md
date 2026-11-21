# Baseline records (2026-11-19)

| Record | Command | Exit | Observation |
| --- | --- | --- | --- |
| 01-django-check | manage.py check (settings_test) | 0 | No issues |
| 02-django-test | manage.py test app01 | 0 | 0 tests found (upstream placeholder only) |
| 03-pytest-collect | pytest --collect-only | 5 | No tests collected: explicit zero baseline, not RED |
| 04-pytest-collect-after-reorg | pytest --collect-only | 0 | 3 characterization tests collected |
| 05-characterization | pytest characterization | 1 | Operator test error: omitted the API-required `user` field (400). Kept as evidence |
| 06-django-test-after-reorg | manage.py test app01 | 0 | 0 tests: Django's runner ignores pytest-style functions; use pytest as the suite runner |
| 07-characterization-fixed | pytest characterization | 0 | 3 passed after adding the `user` field |

Probe observations (operator script, SQLite): title length 200 accepted / 201 rejected / blank rejected;
duplicate `tag_names` -> HTTP 500; 101-character tag accepted; cross-user `parent` accepted;
PATCH `user` reassigns ownership. These are candidates, confirmed only by recorded tests.
