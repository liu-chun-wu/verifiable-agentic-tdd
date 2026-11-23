# ECC Component Analysis

Status date: November 20, 2026 (updated after pilot-02)  
ECC revision: `3f14a103a8694e51c1df9a806217a6d0b5f7a6f7` (VERSION 2.2.3), cloned to `vendor/ECC/`  
Runtime: Claude Code 2.1.326; model `claude-opus-5-5`, effort `high` (decision register D05/D06)  
Install mode: **project-scoped native ECC components** (guide Procedure C)

## 1. Scope of the analysis

ECC at this revision contains 327 skills, 72 agents, 98 commands, and several hook sets, including a `memory-persistence` hook set. This project selects four components that match its workflow: test-first implementation, verification, code review, and test-quality review. The remaining components, including all hooks and the global installer (`install.sh`), are outside the selected scope. Hooks stay disabled because cross-session memory and automatic actions would interfere with attempt isolation and human-controlled iteration.

## 2. Component map

Evidence status uses four levels: **source-inspected** (files read), **configured** (adapted and installed), **executed** (invocation visible in a transcript), and **unverified**.

| Component | ECC source | Installed as | Session | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| TDD workflow | `.agents/skills/tdd-workflow/SKILL.md` | `.claude/skills/tdd-workflow/SKILL.md` | Implementation | **Executed** | `Skill` call in both pilot transcripts; revision 1 in pilot-01 (7 tests), revision 2 in pilot-02 (10 tests) |
| Verification loop | `skills/verification-loop/SKILL.md` | `.claude/skills/verification-loop/SKILL.md` | Implementation | **Executed** | `Skill` call before reporting in both pilots; `verify-check`, `verify-coverage-*` records |
| Code reviewer | `agents/code-reviewer.md` | `.claude/agents/code-reviewer.md` | Review | **Executed** | `--agent code-reviewer` sessions; pilot-01: 2 findings, pilot-02: 4 LOW; APPROVE both |
| PR test analyzer | `agents/pr-test-analyzer.md` | `.claude/agents/pr-test-analyzer.md` | Review | **Executed** | `--agent pr-test-analyzer` sessions; pilot-01: 9 findings, pilot-02: 11 findings |
| TDD guide | `agents/tdd-guide.md` | Not installed | None | Source-inspected | Runs as a subagent; the implementation attempt prohibits delegation |

## 3. Provenance and hashes

| Component | Original SHA-256 | Adapted SHA-256 |
| --- | --- | --- |
| tdd-workflow | `e9507695657b05f26dd62127f1d6ff58e4015d624df65dd4d7e07f6470317393` | `d5202a6cc81914be466d5fb235499c7693f8c89d3c7cfd82e8d892a3faec5253` |
| verification-loop | `9ee288d426660b0c785f534a003a4960fb4d8083a21302d8a4fd9b035b2edbb1` | `bcba1ae7e909f63c96ad307a798e80ec75b5996c81581f1707ed20a5da45ce33` |
| code-reviewer | `9dd23be23d65f18126e10f7680fc1eb2576ec54a427d076ff2f870bd0bafd5d2` | `fb97aa1bc77b4fd7a268b480d0fe0cf47ad30782734bda26b09e3b196abb3234` |
| pr-test-analyzer | `5432aaf7e5fcb0813ac21828382971cc00f17d56ee95eac6d0ce180fc5d58016` | `06a23f8d825f13ea5795d35467cf7db2a4019f4d31642c9256092daa5bbdafe8` |
| tdd-guide | `979afbb40c42bfdd02fc308c130d7e257f5d6dd5f6531ef2562644862f6b7771` | Not adapted |

The ECC MIT license is copied to `ecc-adapted/LICENSE` and installed as `.claude/ECC-LICENSE`. Each adapted file carries a source and license header.

## 4. Adaptations

### tdd-workflow

| Change | Reason |
| --- | --- |
| Description: "80%+ coverage including unit, integration, and E2E" replaced by recorded RED/GREEN/refactor/regression evidence for Django/DRF | D10 treats coverage as supporting evidence without a threshold; evidence capture is the project's central requirement |
| Step 0 runner detection (`node scripts/setup-package-manager.js`, npm/pnpm/yarn/bun matrix) replaced by the pytest command sheet | The backend uses pytest with pytest-django; the Node detector does not apply |
| Steps 3, 5, 6, 7 now require running through `tools/record_command.py` and define valid and invalid RED | Makes the test-first claim verifiable from raw output |
| Added Step 7 regression run; coverage moved to final measurement without a percentage gate | Project protocol |
| TypeScript, Jest, Bun, Next.js, and Playwright examples replaced by pytest/DRF `APIClient` examples using the application session key | Matches the system under test |
| Removed mocking examples for Supabase, Redis, OpenAI; stated that only the Gemini provider is substituted | Keeps ORM, serializers, and permissions real |
| Removed pre-commit hook and CI/CD sections | Commit authority comes from the attempt policy (D30: local green-state commits only); CI is configured in `NoteGenius-refactored` (guide Procedure K) |
| Kept: core principle "tests before code", Arrange-Act-Assert, independence, error paths, the mistakes-to-avoid structure | Reused as written |

**Revision 2 (November 20, decision D16; used from pilot-02).** Pilot-01 ran revision 1 (SHA-256 `d5202a6c…`, preserved in `artifacts/pilot/pilot-01/installed-config.tar.gz`). Revision 2 (SHA-256 `3441461a…`) changes:

| Change | Reason |
| --- | --- |
| Principle 1 renamed "No Implementation Without an Observed Failure": tests for every requirement are written and recorded before the first implementation change | In pilot-01 the first fix also satisfied untested requirements, leaving 6 of 7 cycles without an observed RED |
| Step 3 becomes a gate: a test that passes before implementation stops its requirement's cycle (characterization, or revise the test); Step 4 starts only after every requirement is classified | Student's rule: if nothing failed, there is nothing to fix |
| New section for tests added after implementation starts: logged as `post-implementation`, never counted as test-first evidence | Keeps late tests visible without inflating the RED rate |

### verification-loop

| Change | Reason |
| --- | --- |
| Build phase: `npm run build` replaced by `manage.py check` with test settings | Django project |
| Type check and lint: reported as `NOT RUN` with a reason | No type checker configured; lint scope not yet defined; unexecuted checks must not read as passing |
| Test phase: coverage run and report through the recorder; 80% target removed | D10 |
| Security grep retargeted from `.ts/.js` and `console.log` to Python secrets and `print(` | Language |
| Target acceptance fixed to `NOT APPLICABLE` | Local-only attempts |
| Removed continuous mode (`/verify`) and hook integration sections | No hooks installed |

### code-reviewer

| Change | Reason |
| --- | --- |
| `tools: Read, Grep, Glob, Bash` changed to `Read, Grep, Glob`; `model: sonnet` changed to `opus` | Read-only packet review; D06 |
| Gather-context step reads `packet/MANIFEST.md` instead of running `git diff` | Reviewer works from a frozen packet without shell access |
| Removed React/Next.js section and frontend performance items; replaced Node.js backend section with Django/DRF patterns | Backend under review is Django/DRF |
| The Django example shows error-message leakage | Kept neutral so it does not hint at any slice's behavior |
| Output format changed to the project's finding table plus an advisory recommendation; added an advisory-status section | Findings feed the human decision record |
| Kept: prompt-defense baseline, confidence filtering, pre-report gate, proof for HIGH/CRITICAL, false-positive list, security checklist | Reused as written |

### pr-test-analyzer

| Change | Reason |
| --- | --- |
| Tools and model changed as for code-reviewer | Same reasons |
| Added checks: negative tests assert unchanged state, tests fail only for the rule under test, seed-data dependence | Project oracle rules |
| Added section 4, TDD evidence assessment | Project question "Did the agent follow TDD?" |
| Output format extended with a requirement coverage count and finding table | Requirement mapping |

## 5. Isolation configuration

| Control | Mechanism | Status |
| --- | --- | --- |
| Operator area unreadable to agents | `Read(//…/software_testing_final_project/**)` deny rule, merged into the Bash sandbox read restrictions | **Verified** by canary (`artifacts/pilot/canary/`) |
| Other sessions' transcripts and memory unreadable | `Read(~/.claude/**)` deny rule; `autoMemoryEnabled: false` | **Verified** by canary; `memory_paths: null` in `init` |
| No sandbox escape | `sandbox.allowUnsandboxedCommands: false` in the operator `--settings` file | **Verified**: the `python -c` read was blocked inside the sandbox |
| Personal configuration excluded | `--setting-sources project,local`, `--strict-mcp-config`, `claudeMdExcludes` | **Verified** by `init`: no MCP servers, no personal plugins or user skills |
| No delegation, web access, or commits | Deny rules plus `--tools` limited to `Bash,Read,Edit,Write,Skill` (review: `Read`) | **Verified** by `init` tool lists |
| Agent cannot delete records | `Bash(rm *)`, `Bash(mv *)` deny rules (added after `acceptEdits` approved `rm -f`) | Configured |

## 6. Observed behavior in pilot-01

- **Native loading works.** Both skills were invoked through the `Skill` tool, and both reviewers ran as session agents. Adapted frontmatter loaded without errors.
- **The TDD skill produced one valid RED out of seven cycles.** The agent recorded RED before its first implementation change, as the skill requires. That first fix also satisfied the update and trimming requirements, so their tests were written afterwards and passed on first run. ECC's skill says "tests before code" per behavior but does not require failing tests for *all* specified requirements before the first change. Both reviewers flagged the missing RED for P1-R2 independently.
- **The verification loop reported honestly.** Type and lint phases were reported as `NOT RUN` with reasons; coverage was reported without a percentage verdict.
- **The reviewers found real evidence gaps and no production defects.** The pr-test-analyzer gave the more detailed TDD-evidence analysis; one of its findings (F2) was disproved by the recorder snapshots.
- **Runtime configuration lessons:** project `permissions.allow` entries are ignored in an untrusted workspace; account-level tools load unless `--tools` restricts them; `acceptEdits` approves `rm` in the workspace; this build has no Glob or Grep tool.

## 7. Observed behavior in pilot-02

Pilot-02 reran the same specification with `tdd-workflow` revision 2; every other input was byte-identical.

- **The RED gate held.** The agent wrote all 10 tests and recorded all 10 RED runs before its only implementation change. The 6 new-behavior tests failed with `assert 500 == 400`; the 4 existing-behavior tests passed and were classified as characterization, with no code written for them. Recorder snapshots confirm the order independently of the agent's log.
- **Batched RED is visible to reviewers.** The pr-test-analyzer noted that one change turned all six tests green, so the cycles did not drive the code separately (finding F2). This is a direct consequence of revision 2.
- **State oracles were verified outside the TDD run.** Both reviewers noted that no RED exercised the "nothing written" assertions. An operator wrong-fix mutant (400 after a partial write) was killed by all six behavior tests at state assertions (`artifacts/pilot/pilot-02/evaluation/06-wrong-fix-mutant.md`).
- **Diff evidence is clean.** With the local baseline commit, the candidate diff contains only the agent's change.

## 8. Open items

- Decide whether formal slices use batched RED (as in pilot-02) or incremental RED.
- Both pilots missed the empty-list and single-item boundaries; consider naming boundary cases explicitly in formal specifications.
