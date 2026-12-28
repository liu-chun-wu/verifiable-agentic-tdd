# Repository Structure

This file describes every folder in the repository and the agent workspaces outside it. For the project goal and workflow, see [README.md](README.md). The file retention rules are in [CLAUDE.md](CLAUDE.md).

## Overview

Each column is one top-level folder of the repository, except the last, `~/ngtdd-workspace/`, which sits outside it. White boxes are tracked by git; grey dashed boxes are git-ignored; orange boxes are outside the repository.

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 18, "rankSpacing": 14, "padding": 6, "subGraphTitleMargin": {"top": 4, "bottom": 10}}}}%%
flowchart TB
    subgraph WS["~/ngtdd-workspace/"]
        direction TB
        WS1["NoteGenius/<br/>implementation"]
        WS2["review-pilot-NN/<br/>reviews"]
    end
    subgraph OTHER["ecc-adapted/, vendor/"]
        direction TB
        ECC["ecc-adapted/<br/>ECC skills, agents"]
        VEN["vendor/ECC/<br/>pinned clone"]
    end
    subgraph ART["artifacts/"]
        direction TB
        ART1["baseline/"]
        ART2["pilot/canary,<br/>permission-check"]
        ART3["pilot/pilot-01 to 03<br/>one per attempt"]
    end
    subgraph OP["operator/"]
        direction TB
        OP1["decisions.md"]
        OP2["specifications/,<br/>prompts/, agent-input/"]
        OP3["references/<br/>hidden, unreleased"]
        OP4["released-references/"]
        OP5["evidence tools"]
        OP6["dashboard/,<br/>build-docs.py"]
    end
    subgraph DOC["doc/"]
        direction TB
        DOC0["design, plan,<br/>guide, analyses"]
        DOC1["final-project-<br/>requirements/"]
        DOC2["progress-report/"]
        DOC3["reference/<br/>notegenius/"]
        DOC4["html/<br/>generated view"]
    end

    DOC0 ~~~ DOC1
    DOC1 ~~~ DOC2
    DOC2 ~~~ DOC3
    DOC3 ~~~ DOC4
    OP1 ~~~ OP2
    OP2 ~~~ OP3
    OP3 ~~~ OP4
    OP4 ~~~ OP5
    OP5 ~~~ OP6
    ART1 ~~~ ART2
    ART2 ~~~ ART3
    ECC ~~~ VEN
    WS1 ~~~ WS2

    classDef tracked fill:#FFFFFF,stroke:#3D4A5C,color:#14213D
    classDef ignored fill:#F1F1F1,stroke:#9A9A9A,stroke-dasharray:4 3,color:#5A6472
    classDef outside fill:#F3EADF,stroke:#B35F00,color:#14213D
    class DOC0,DOC1,DOC2,DOC3,OP1,OP2,OP4,OP5,OP6,ART1,ART2,ART3,ECC tracked
    class DOC4,OP3,VEN ignored
    class WS1,WS2 outside
```

## Top level

| Path | Meaning |
| --- | --- |
| `README.md` | Project goal, workflow, expected deliverables, and current status |
| `Structure.md` | This file: folder layout and file meanings |
| `CLAUDE.md` | Repository instructions, including the file retention policy |
| `.gitignore` | Ignore rules that implement the retention policy |
| `doc/` | Course materials, project design, plans, and reports |
| `ecc-adapted/` | Master copies of the ECC components adapted for this project |
| `operator/` | Human/operator area: decisions, specifications, hidden references, prompts, agent settings, reusable tools |
| `artifacts/` | Preserved evidence: baseline records, isolation checks, pilot runs, evaluations, reviews |
| `vendor/ECC/` | Pinned ECC clone used as the adaptation source (git-ignored) |

## `doc/`

| Path | Content |
| --- | --- |
| `project-design.md` | Project design: governance model, roles, evaluation metrics |
| `project-execution-plan.md` | Dated schedule, scope, success criteria, risks |
| `detailed-execution-guide.md` | Operator procedures A–M, decision register, Claude Code configuration |
| `ecc-component-analysis.md` | Selected ECC components, adaptations, hashes, and execution status. It stays at this path because the installed ECC skill and agent files name it |
| `presentation-style-guide.md` | Slide-deck preferences for the progress and final decks: fonts, theme, layout, code panels, speaker notes |
| `final-project-requirements/` | The course's requirements for the final project (below) |
| `final-report.md` | Final report (English; course structure with the Test Strategy Document, TDD journey, refactoring example, AI Process Statement); the Word version for submission is built from it |
| `Group_5_FinalReport.docx`, `Group_5_FinalReport.pdf` | Submission versions of the final report, built from `final-report.md` by `operator/build-report-docx.py` (A4, single spacing) |
| `final-presentation/` | Final presentation: `Group_5_Slides.pptx` and `.pdf` (built by `build-slides.js`), the Traditional Chinese speech `final-speech-zh.md` (also the speaker notes), and `final-demo-runsheet.md` (timeline, live demo, backup video) |
| `progress-report/` | Progress-report materials for November 24 (below) |
| `html/index.html` | One-page HTML view of `README.md`, `Structure.md`, and `progress-report/progress-report.md` with diagrams as inline SVG, built by `operator/build-docs.py`; opens offline; git-ignored |
| `html/diagrams/` | Diagram cache of `operator/build-docs.py`: one SVG per Mermaid diagram, keyed by its normalized source; git-ignored |
| `reference/notegenius/` | NoteGenius background material (README, final report, API and table plans) |

### `doc/final-project-requirements/`

| File | Content |
| --- | --- |
| `README.md` | What each PDF requires, where the plan covers it, and requirements not yet stated in the plan |
| `final-project-description.pdf` | Course project description: categories, required deliverables, reference grading, timeline |
| `final-project-presentation-and-report-guidelines.pdf` | Report structure, presentation and demo rules, submission checklist |

### `doc/progress-report/`

| File | Content |
| --- | --- |
| `progress-report.md` | Progress report with the pilot results |
| `ecc-progress-report-plan.md` | Plan for the ECC progress report and demo |
| `progress-demo-runsheet.md` | Minute-by-minute presentation timeline, likely questions, fallbacks |
| `progress-demo-speech-zh.md` | Traditional Chinese speech script; the deck's speaker notes use the same text |

## `ecc-adapted/`

| Path | Content |
| --- | --- |
| `LICENSE` | ECC MIT license, copied from the pinned clone |
| `implementation/.claude/` | Installed into the implementation workspace: `skills/tdd-workflow` (revision 2), `skills/verification-loop`, `settings.json` |
| `review/.claude/` | Installed into each pilot review workspace, and copied to `NoteGenius-refactored`'s `.github/review/.claude/` for the CI review (D32): `agents/code-reviewer.md`, `agents/pr-test-analyzer.md`, `settings.json` |

Each adapted file carries a header naming its ECC source and revision. The reasons for every change are listed in `doc/ecc-component-analysis.md`.

## `operator/`

Agents cannot read this directory: the operator settings deny reads of the whole repository, and the Bash sandbox enforces the same rule.

| Path | Content |
| --- | --- |
| `decisions.md` | Decision register (D01–D40): who decided what, when, and the evidence |
| `specifications/` | Approved public specifications (`pilot-01.md`, `pilot-03.md`; pilot-04 reuses `pilot-03.md`, D39) |
| `references/` | Unreleased hidden references and the records of evaluation runs that execute them (`evaluations/<attempt>/`); git-ignored. Empty after the pilot release |
| `released-references/pilot-01/` | PILOT-01 hidden reference and executable reference tests, released unchanged on 2026-11-21 (D20), with `RELEASE.md` |
| `released-references/pilot-03/` | PILOT-03 hidden reference and executable reference tests, released unchanged on 2026-11-21 (D26), with `RELEASE.md` |
| `released-references/pilot-05/` | PILOT-05 property reference (Hypothesis properties PROP-01 to PROP-03 for specification PILOT-03), used by pilot-05 and pilot-06, released unchanged on 2026-11-26 (D47), with `RELEASE.md` |
| `released-references/slice-01/` | S1-REF v1 case table and executable reference tests (27 rows), released unchanged on 2026-12-26 (D50), with `RELEASE.md` |
| `released-references/slice-02/` | S2-REF v1 case table and executable reference tests (28 rows), released unchanged on 2026-12-26 (D52), with `RELEASE.md` |
| `released-references/slice-03/` | S3-REF v1 case table and executable reference tests (22 rows), released unchanged on 2026-12-28 (D54), with `RELEASE.md` |
| `agent-input/` | Agent-facing command sheets per attempt (`pilot-01/` to `pilot-04/`), copied into the workspace before each attempt |
| `prompts/` | Exact prompts given to implementation, review, and canary sessions |
| `claude-impl-settings.json` | Claude Code settings for implementation sessions: read-deny rules, sandbox, allowed and denied commands |
| `claude-agent-settings.json` | Base settings for review sessions |
| `claude-canary-settings.json` | Settings for the isolation canary check |
| `freeze-attempt.py` | Freezes an attempt: copies and verifies agent records, indexes and slims snapshots, archives the candidate, checks configuration integrity; `--start` for formal attempts records the start and candidate SHAs |
| `index-snapshots.py` | Builds `CHANGES.md`, `EDITS.md`, `changes/`, and `file-versions/` for an attempt; with `--slim`, removes the full snapshot archive after a verified rebuild |
| `evaluate-attempt.sh` | Runs the candidate suite, hidden reference on candidate and baseline (recorded privately), agent tests on baseline, agent-only coverage, and diff coverage; with `--properties`, also the reference's Hypothesis properties twice on candidate and baseline in the evaluator environment, writing counterexamples privately and counts to `reference-summary.json` (D41, D43); slims its snapshots |
| `evaluator-requirements.lock.txt` | Package lock of the evaluator environment `~/ngtdd-workspace/evaluator/.venv`: the agent lock plus Hypothesis; used only for hidden-reference property runs (D41, D43) |
| `diff-coverage.py` | Diff coverage of an attempt's production changes by the agent-only suite; writes `evaluation/diff-coverage.json` (D41, guide G1b) |
| `run-pipeline.py` | Post-launch pipeline of one formal attempt in the D45 order: freeze, TDD-evidence check, local hidden-reference evaluation, push and PR, summary comment, CI wait and artifact download, review isolation check, summary update; resumable (guide F6) |
| `post-attempt-summary.py` | Posts or edits the attempt-summary comment on the PR (counts only until release) and keeps every version in `pr-summary/` (D45) |
| `check-review-isolation.py` | Checks each CI review transcript for `Read`-only tools and packet-only reads; writes `review-isolation.json` (D45) |
| `mutation-attempt.sh` | Bounded mutmut analysis of one module, killed by the agent tests only; options `--add-tests`, `--venv`, and `--out` run the reference mutation check with hidden-reference tests into a private folder (D43, T6) |
| `tdd-check.py` | TDD-evidence check of a frozen attempt from its command records and commits; writes `tdd-check.json` with the RED-gate verdict (guide F6) |
| `publish-attempt.py` | Writes `review-input/<slice>/<attempt>/`, makes the TDD-result commit, pushes, and opens or updates the PR (guide F6) |
| `build-review-packet.sh` | Builds a review workspace and hashed packet from frozen evidence (pilot procedure; formal slices review in CI, D32) |
| `demo-replay.sh` | Deterministic replay of a frozen attempt (GREEN, then RED with the change reverted); needs no AI service |
| `dashboard/` | Read-only workflow dashboard on 127.0.0.1 (`server.py`; pages `overview.html`, `dashboard.html`, shared `common.js`). The overview lists every attempt under `artifacts/` with its stage, agent status and D16 result; running attempts are found through `$AGENT_EVIDENCE`. Each attempt page shows the agents, RED/GREEN grid, hidden answer, requirement, coverage, and mutation panels, and the decision, live or as a replay. The hidden-answer panel shows example and property results separately, and the coverage panel shows diff coverage of the attempt's changes when present (D41, D43). Attempts with `"workflow": "formal-d45"` use the D45 stage order and show the attempt-summary comment and the review isolation result (D45). Pilot attempts use the local-flow layout; formal attempts use the D33 layout with a GitHub PR and CI panel read through `gh api` (`--offline` turns that off) (D38). Writes nothing |
| `build-docs.py` | Builds `doc/html/index.html` from `README.md`, `Structure.md`, and `doc/progress-report/progress-report.md` with pandoc; renders Mermaid diagrams to inline SVG with headless Chrome and re-renders only diagrams whose normalized source changed (`--rerender` forces all) |
| `build-report-docx.py` | Builds the Word version of a Markdown report (Mermaid diagrams rendered to PNG, cover page, column widths, A4, Times New Roman and DFKai-SB); `--line-spacing` sets the spacing |

## `artifacts/`

Command records come from `tools/record_command.py`. Each record folder holds `output.log` and `command.json` (command, exit code, timestamps, and the hash of every snapshotted source file). The recorder's `before/` and `after/` snapshot directories are packed into one `.tar.gz` per evidence group when an attempt is frozen.

| Path | Content |
| --- | --- |
| `baseline/` | Source and environment record, upstream archive hash, baseline test runs `01`–`07` (summary in its `README.md`), packed snapshots. The upstream archive is ignored; regenerate it with `git archive` at the pinned revision |
| `pilot/installed-config.sha256` | Hashes of the configuration installed for pilot-01 |
| `pilot/canary/` | Isolation canary transcript (token values are operator-only) |
| `pilot/permission-check/` | Transcript of the permission configuration check |
| `pilot/pilot-01/` | First pilot attempt (TDD skill revision 1) |
| `pilot/pilot-02/` | Second pilot attempt on the same specification (TDD skill revision 2, decision D16) |
| `pilot/pilot-03/` | Third pilot attempt, specification PILOT-03 (duplicate tag names on `/api/tags/`): live test of the workflow dashboard (D21, D24); reviewed, reference released (D26) |
| `pilot/pilot-04/` | Fourth pilot attempt, specification PILOT-03 reused: end-to-end run of the formal workflow (D30–D38) with PR #5 and CI in `NoteGenius-refactored`; accepted as its verification, PR closed without merging (D39, D40) |
| `pilot/pilot-05/` | Fifth pilot attempt, specification PILOT-03 reused: formal workflow with the D41 additions (Hypothesis properties in the hidden reference, diff coverage, reference mutation check) and PR #7; accepted, PR closed without merging (D43, D44); the D45 summary tools were tried on its PR |
| `pilot/pilot-06/` | Sixth pilot attempt, specification PILOT-03 reused: the formal workflow in the D45 order run by `operator/run-pipeline.py` (evaluation before the push, attempt-summary comment, review isolation check) with PR #9; accepted as verification of D45, PR closed without merging (D46, D47) |
| `slice-01/attempt-01/` | S1 (parent-note validation), formal attempt-01: Issue #11, PR #12; accepted with four known limitations and merged (D49, D50) |
| `slice-02/attempt-01/` | S2 (note-image access), formal attempt-01: Issue #13, PR #14; accepted with two known limitations and merged (D51, D52) |
| `slice-03/attempt-01/` | S3 (the note `user` field), formal attempt-01: Issue #15, PR #16; accepted with two known limitations and merged (D53, D54) |
| `refactor-01/` | Operator refactoring of `NoteViewSet` (PR #17): before and after runs of the tests plus the released references, coverage of `views.py`, an unsafe control variant, CI record; `README.md` explains each run (D55) |

### Files in each pilot folder

| File | Content |
| --- | --- |
| `launch-command.sh`, `transcript.jsonl` | Exact launch command and raw agent transcript |
| `agent-records/` | The agent's recorded RED/GREEN/regression runs (`output.log`, `command.json`), cycle log, and attempt report |
| `agent-records/CHANGES.md` | **Start here:** which files changed between recorded runs, labeled test or implementation, with links to diffs |
| `agent-records/EDITS.md` | Every `Write`/`Edit` the agent made, in order, with the next recorded run |
| `agent-records/changes/NN-<run>.diff` | One unified diff per change; `00-before-first-run.diff` holds the tests written before the first run |
| `agent-records/file-versions/` | Each file version that differs from baseline commit `e58e5f0`, stored once by SHA-256, with `MANIFEST.json`; with the baseline it rebuilds every snapshot |
| `candidate-backend.tar`, `candidate-tracked.diff` | Frozen candidate; hashes are in `run-manifest.json` |
| `run-manifest.json` | Revisions, model, settings, scope, timestamps, exit code, frozen hashes, configuration check, mutation summary, artifact index |
| `test-requirement-map.json` | Mapping of agent tests to hidden-reference cases |
| `review-*.jsonl`, `review-*.md` | Raw transcripts and results of the two ECC review agents |
| `installed-config.tar.gz` (pilot-01), `installed-config.sha256` (pilot-02) | Configuration that shaped the run |
| `freeze-record.json` (pilot-02) | Output of `operator/freeze-attempt.py` |
| `human-review.md` (pilot-01, pilot-04) | Human dispositions of review findings (pilot-01 deferred, D17; pilot-04 decided, D40) |
| `tdd-check.json` (pilot-04 on) | Output of `operator/tdd-check.py`: RED-gate verdict with RED and GREEN excerpts (D36); from S1 on also record times and a `timeline` block (D48) |
| `publish-record.json` (pilot-04) | Output of `operator/publish-attempt.py`: branch, TDD-result commit, PR URL, mutation target |
| `ci/` (pilot-04) | Downloaded CI results: the run record (`run-<id>.json`) and `tests/` (JUnit, coverage JSON and summaries) |
| `review-isolation.json` (pilot-05 on) | Output of `operator/check-review-isolation.py`: reviewers used only `Read` on packet files (D45) |
| `pr-summary/` (pilot-05 on) | Every posted version of the attempt-summary comment (`NN-<stage>.md`) and `record.json` with the comment ID and times (D45) |
| `evaluation-run1-invalid/` (pilot-04) | First local evaluation, invalid because `evaluate-attempt.sh` removed the committed agent tests from the baseline tree; preserved as evidence (`run-manifest.json`, `human-review.md`) |

### `evaluation/` in each pilot folder

| Entry | Content |
| --- | --- |
| `01`–`04` | Operator replay of the candidate suite, hidden reference on candidate and baseline, agent tests on baseline. In the pilots all four are here because the pilot reference is released; from S1 on, `02` and `03` are recorded privately |
| `05-*`, `agent-only-coverage.json` | Agent-only coverage run and reports for the fixed module scope |
| `file-versions/` | The only file versions in the evaluation snapshots that differ from the frozen candidate (for the pilots: the released reference tests, the original `serializers.py`, an empty `__init__.py`) |
| `reference-summary.json` (pilot-04 on) | Pass/fail counts of the private hidden-reference runs; from pilot-05 on also a `properties` section with counts only (D41) |
| `diff-coverage.json` (pilot-05 on) | Diff coverage of the attempt's production changes by the agent-only suite (D41) |
| `07-mutation/` | Downloaded CI mutation results with the operator's survivor triage (`triage.md`) |
| `02p-*`, `03p-*`, `counterexamples.json` (pilot-05, pilot-06) | Property runs on candidate and baseline with their repeat runs, and the shrunk counterexamples; private until the reference release (D41, D47) |
| `08-mutation-examples/`, `08-mutation-properties/` (pilot-05) | Reference mutation check: the same module killed by the hidden examples and by the properties (D43, T6) |
| `reference-runs-snapshots.tar.gz` | Packed snapshots of the hidden-reference runs, moved here on release |
| `06-wrong-fix-mutant.md` (pilot-02) | Hand-built wrong-fix mutant check for both pilots |
| `07-mutation/` | mutmut configuration, console log, results, survivor diffs, and `triage.md` |
| `07-mutation-attempt1-invalid/` (pilot-02) | First mutmut run, invalid because `manage.py` was not copied; preserved as evidence |

## Workspaces outside this repository

The agents work in `~/ngtdd-workspace/`, outside this repository, so that one read-deny rule protects everything above.

| Path | Meaning |
| --- | --- |
| `~/ngtdd-workspace/NoteGenius/` | Implementation workspace: NoteGenius clone on local branch `ngtdd-baseline` (baseline commit `e58e5f0`, not pushed), `.venv`, test infrastructure, `tools/record_command.py`, installed `.claude/`, `.agent-input/`, `.agent-evidence/` |
| `NoteGenius-refactored` on GitHub (D07, private copy of NoteGenius with full history) | Formal slices: slice branches, Issues, PRs, CI, review comments, merges; receives `review-input/<slice>/<attempt>/` but no raw evidence or hidden references |
| `~/ngtdd-workspace/review-pilot-01/` to `review-pilot-03/` | Review workspaces with the installed review agents; each packet is deleted after its reviews, and its hash list is kept as `review-packet-manifest.md` in the attempt folder |

```mermaid
flowchart LR
    A["operator/<br/>specification, prompt, settings"]
    B["~/ngtdd-workspace/NoteGenius<br/>implementation session"]
    C["artifacts/<br/>frozen evidence"]
    D["~/ngtdd-workspace/review-*<br/>review sessions"]
    E["operator/references/<br/>hidden reference"]
    F["operator/decisions.md<br/>human decision"]

    A -->|"copied inputs"| B
    B -->|"copied and hashed records"| C
    C -->|"review packet"| D
    D -->|"review transcripts"| C
    E -->|"evaluation runs"| C
    C --> F
```

The diagram shows the pilot flow. Formal slices push to `NoteGenius-refactored` after a local TDD-evidence check and run tests, coverage, mutation, and both reviews in CI (D30–D33; guide Procedures F6, I, and K).

## Publication notes

- `.gitignore` excludes `vendor/` (144 MB), `operator/references/`, the regenerable upstream archive, loose recorder snapshots, and Python and coverage byproducts.
- `operator/references/` stays ignored until all formal implementation attempts are finished, so the hidden references cannot be pushed early.
- The remaining tracked content is a few megabytes: documents, configuration, raw command records, transcripts, and packed snapshots.
