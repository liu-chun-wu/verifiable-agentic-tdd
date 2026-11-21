# Independent reference PILOT-03 (operator only; never give to the implementation agent)

Prepared: 2026-11-21 by the operator assistant in a separate context from the implementation agent. Validated by the student 2026-11-21 (decision D21). Checked by the operator assistant in disposable copies: 6 of 12 fail on the baseline (all P3-R1/P3-R2 rows, UNIQUE constraint error) and 12 of 12 pass on a sample fix.
Specification: operator/specifications/pilot-03.md, version 1

| Ref ID | Requirement | Partition / boundary | Input | Oracle |
| --- | --- | --- | --- | --- |
| REF-01 | P3-R1 | Exact duplicate | user owns `work`; POST `{"name": "work"}` | 400; `name` key; user's tags still exactly `{work}`; total tag count unchanged |
| REF-02 | P3-R1 | Duplicate after whitespace trimming | user owns `work`; POST `{"name": "  work  "}` | 400; `name` key; no new tag |
| REF-03 | P3-R1 | Duplicate among several owned tags | user owns `a`, `b`, `c`; POST `{"name": "b"}` | 400; user's tags still exactly `{a, b, c}` |
| REF-04 | P3-R3 | Name used only by another user | other user owns `work`; POST `{"name": "work"}` | 201; session user now owns `work`; other user's tag unchanged |
| REF-05 | P3-R3 | Case differs (distinct by definition) | user owns `work`; POST `{"name": "Work"}` | 201; user owns `{Work, work}` |
| REF-06 | P3-R3 | New distinct name (regression) | user owns `work`; POST `{"name": "home"}` | 201; user owns `{home, work}` |
| REF-07 | P3-R2 | PATCH rename to an owned name | user owns `work`, `home`; PATCH `home` with `{"name": "work"}` | 400; `name` key; names still `work` and `home` |
| REF-08 | P3-R2 | PUT rename to an owned name | as REF-07, with PUT | 400; `name` key; names unchanged |
| REF-09 | P3-R2 | PATCH rename to an owned name after trimming | as REF-07, name `" work "` | 400; names unchanged |
| REF-10 | P3-R3 | PUT with the tag's own current name | user owns `home`; PUT `home` with `{"name": "home"}` | 200; name stays `home` |
| REF-11 | P3-R3 | PATCH rename to a name only another user has | other user owns `trip`; PATCH `home` with `{"name": "trip"}` | 200; tag renamed to `trip`; other user's tag unchanged |
| REF-12 | P3-R3 | PATCH rename to a new distinct name | PATCH `home` with `{"name": "house"}` | 200; tag renamed to `house` |

Mandatory: REF-01, REF-02, REF-04, REF-07, REF-08, REF-10. Remaining rows strengthen partition coverage; report them separately.
