# NoteGenius Reference Documents

This directory preserves application documents supplied by the user for specification writing, test planning, and understanding NoteGenius. The source documents retain their existing filenames and contents. This inventory was inspected on November 17, 2026.

## Document inventory

| File | Contents | Intended use |
| --- | --- | --- |
| [API planning](API規劃.csv) | HTTP methods, endpoint paths, functionality, login requirements, request parameters, and response summaries for users, notes, tags, image uploads, and AI chat | Identify candidate API requirements and acceptance criteria |
| [Database planning](資料表規劃.csv) | Models, fields, types, and selected constraints for `users`, `notes`, `tags`, `note_tags`, and `note_images` | Identify relationships, boundary values, uniqueness rules, and ownership invariants to investigate |
| [Original application report](final_report.pdf) | A 12-page web-programming project report covering project goals, planned functionality, architecture, frontend design, API/database planning, schedule, and task allocation | Understand the original application context and design intent |

Both CSV files use UTF-8 with a byte-order mark. Preserve that encoding when editing them, or document any deliberate conversion.

## Provenance and version status

- The files were copied into this directory by the user.
- The application report identifies the source repository as [NoteGenius](https://github.com/liu-chun-wu/NoteGenius), on PDF page 12.
- Original publication/export dates and corresponding source-code revisions have not been established for these copies.
- These documents have not been fully reconciled with the implementation revision selected for the software-testing project.
- `final_report.pdf` is the original application report. The current software-testing project's final report is a separate deliverable.

## How to use these references

1. Select the relevant endpoint, model, or relationship and record its source location: CSV data row or PDF page.
2. Compare it with the pinned implementation, including routes, serializers, models, migrations, and permission logic.
3. Record discrepancies and obtain a human decision on the intended behavior. Check API prefixes, required payload fields, exact response/status contracts, and ownership rules explicitly.
4. Write the agreed behavior into a versioned, human-approved slice specification. Link the relevant reference document and implementation revision.
5. Derive independent validation requirements and checked test oracles from that approved specification.

Planning summaries may omit details needed for executable tests. Treat unresolved discrepancies as questions until the intended behavior is decided. Observed implementation behavior and historical design intent should remain distinguishable in project records.

These application references may be supplied to the implementation agent. Store hidden validation references and evaluator-only artifacts outside its accessible workspace during formal runs.

## Inspection scope

Both CSV files were read in full. The PDF page inventory and text on pages 1–4 and 11–12 were inspected to establish its identity and scope. Embedded images and the remaining pages were not analyzed for this inventory.

## Related project documents

- [Integrated project design](../../specification-driven-agentic-tdd-notegenius-ecc-integrated.md)
- [Project execution plan](../../project-execution-plan.md)
- [Detailed execution guide](../../detailed-execution-guide.md)
- [ECC progress-report plan](../../progress-report/ecc-progress-report-plan.md)
