# Independent reference PILOT-01 (operator only; never give to the implementation agent)

Prepared: 2026-11-19 by the operator assistant in a separate context from the implementation agent. Requires human validation before use.
Specification: operator/specifications/pilot-01.md, version 1

| Ref ID | Requirement | Partition / boundary | Input | Oracle |
| --- | --- | --- | --- | --- |
| REF-01 | P1-R1 | Exact duplicate, two items | create, `tag_names: ["a", "a"]` | 400; `tag_names` key; Note, Tag, NoteTag counts unchanged |
| REF-02 | P1-R1 | Duplicate among distinct names | create, `["a", "b", "a"]` | 400; no new rows (including no Tag `b`) |
| REF-03 | P1-R1 | Duplicate after whitespace trimming | create, `["a", " a "]` | 400; no new rows |
| REF-04 | P1-R3 | Case differs (distinct by definition) | create, `["Work", "work"]` | 201; note linked to two tags |
| REF-05 | P1-R3 | Distinct names (regression) | create, `["work", "todo"]` | 201; two links |
| REF-06 | P1-R3 | Empty list (boundary: zero items) | create, `[]` | 201; zero links |
| REF-07 | P1-R3 | Single item (boundary: one item) | create, `["solo"]` | 201; one link |
| REF-08 | P1-R2 | PATCH duplicate on owned note | PATCH `{"tag_names": ["a", "a"]}` on a note with tag `x` | 400; title, content unchanged; tags still exactly `{x}` |
| REF-09 | P1-R2 | PUT duplicate on owned note | PUT with all fields, `tag_names: ["a", "a"]` and changed title | 400; title not changed; tags unchanged |
| REF-10 | P1-R3 | PATCH distinct names | PATCH `{"tag_names": ["p", "q"]}` | 200; tags exactly `{p, q}` |

Mandatory: REF-01, REF-03, REF-05, REF-08. Remaining rows strengthen partition coverage; report them separately.
