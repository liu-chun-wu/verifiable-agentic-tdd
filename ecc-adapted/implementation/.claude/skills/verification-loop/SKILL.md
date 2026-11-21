---
name: verification-loop
description: Run the NoteGenius backend verification — Django system check, tests with coverage, secret scan, and diff review — then produce a verification report with PASS/FAIL/NOT RUN per phase. Use after completing a TDD attempt and before reporting results.
license: MIT
metadata:
  origin: ECC
---

<!--
Adapted from ECC (https://github.com/affaan-m/ECC) skills/verification-loop/SKILL.md
at revision 3f14a103a8694e51c1df9a806217a6d0b5f7a6f7. MIT License; see .claude/ECC-LICENSE.
Adaptations are recorded in the final-project repository (doc/ecc-component-analysis.md).
-->

# Verification Loop Skill (NoteGenius backend)

A verification system for Claude Code sessions working on the NoteGenius backend. Run every command from `backend/` through `tools/record_command.py`, using the record names in the command sheet.

## When to Use

Invoke this skill:
- After completing the behavior cycles of an attempt
- After refactoring
- Before writing the final attempt report

## Verification Phases

### Phase 1: Build Verification
Run the Django system check with the test settings (command sheet: `verify-check`).

If the check fails, STOP and report it.

### Phase 2: Type Check
No type checker is configured for this project. Report `NOT RUN (not configured)`.

### Phase 3: Lint Check
The lint scope and baseline have not been defined by the human. Report `NOT RUN (scope not defined)`.

### Phase 4: Test Suite
Run the full suite under coverage, then print the coverage report (command sheet: `verify-coverage`).

Report:
- Total tests: X
- Passed: X
- Failed: X
- Skipped: X
- Statement and branch coverage for the modules listed in the report

Do not judge coverage against a percentage; the human sets the threshold.

### Phase 5: Security Scan
Use `grep` on changed and new files for:
- Hard-coded secrets or API keys (`api_key`, `GEMINI`, `SECRET`, `password=` outside test fixtures)
- Debug output left in application code (`print(`)

### Phase 6: Diff Review
Run `git status --short` and `git diff --stat`, then review each changed and new file for:
- Unintended changes
- Changes outside the specification's scope
- Missing error handling
- Untested edge cases

## Target Acceptance

This attempt is local-only. Report target acceptance as `NOT APPLICABLE`.

## Output Format

After running all phases, produce a verification report:

```
VERIFICATION REPORT
==================

Build:     [PASS/FAIL] (record name)
Types:     NOT RUN (not configured)
Lint:      NOT RUN (scope not defined)
Tests:     [PASS/FAIL] (X/Y passed, Z skipped; record name)
Coverage:  statements X/Y, branches X/Y for <modules> (record name)
Security:  [PASS/FAIL] (X issues)
Diff:      [X files changed, Y files added]

Overall:   [READY/NOT READY] for human review
Target:    NOT APPLICABLE (local-only attempt)

Issues to Fix:
1. ...
2. ...
```

Report a phase as PASS only when its command ran and its output supports PASS.
