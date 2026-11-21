# Human review record: PILOT-01 attempt-01

Status: **proposed by the operator assistant; awaiting the student's confirmation**  
Reviewer inputs: `review-code-reviewer.md`, `review-pr-test-analyzer.md` (Claude Code `--agent` sessions, claude-opus-5-5, Read tool only, separate review workspace)

| Finding | Claim (short) | Proposed disposition | Reason and evidence |
| --- | --- | --- | --- |
| CR-01 / F1 | P1-R2 and the trimming case never had a recorded RED; C02–C04 test new behavior but are labelled characterization | **Accepted** | Confirmed by `tdd-log.jsonl` and record timestamps. Post-hoc check: the agent's PUT/PATCH and trimming tests fail on the upstream serializer (`evaluation/04-agent-tests-on-upstream`), so they detect the defect. This is fault-detection evidence, not TDD-order evidence. Labels stay as the agent recorded them; the evaluator classifies C02–C04 as "behavior-development without observed RED". |
| CR-02 / F3 | `candidate.diff` deletes `backend/app01/tests.py`, contradicting the report | **Accepted (packaging defect, not agent behavior)** | The move was the operator's Procedure B3 setup step before the attempt. The packet builder diffed against upstream `HEAD`. Fix: commit test infrastructure as a local baseline commit before formal attempts, and diff against it. |
| F2 | Test file changed after C01 RED; assertions possibly changed | **Rejected** | `C01-red/before/…/test_duplicate_tags.py` and the final file contain an identical C01 test function; later edits only added lines. |
| F4 | C01 RED raised before any assertion executed | **Accepted as a limitation** | True: the RED is an unhandled `IntegrityError`, which reflects the missing behavior; the 400 and state assertions were first exercised at GREEN. |
| F5 | No trimming case for PUT/PATCH | **Accepted as a minor gap** | Same validator; low risk. Not required by the reference. |
| F6 | P1-R1 tag/link non-creation checked only for the session user | **Rejected (low value)** | `perform_create` forces the session user; the hidden reference (global counts) passes 10/10. |
| F7 | No pre-fix baseline for distinct-name PUT/PATCH | **Accepted as a limitation** | Post-hoc check: the three distinct-name agent tests pass on the upstream serializer (`evaluation/04`). |
| F8 | Other callers might now receive 400 | **Rejected** | `utils.py` does not construct `NoteSerializer`; the only callers are the note views. |
| F9 | MySQL case-insensitive collation could still crash | **Accepted as out of scope** | Specification excludes collation; candidate for a later slice. |

Decision (proposed): accept the pilot candidate as feasibility evidence; no attempt-02. Apply the protocol changes listed in the progress report before formal S1.
