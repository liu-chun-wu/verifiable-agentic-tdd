# Detailed Execution Guide

Verifiable Agentic TDD: A Case Study on NoteGenius  
Prepared: November 17, 2026  
Internal completion: December 22, 2026  
Course deadline: December 29, 2026

## 1. How to use this guide

Use this guide alongside the [execution plan](project-execution-plan.md), [project design](project-design.md), and [progress-report plan](progress-report/ecc-progress-report-plan.md). Execute the numbered procedures in order. Each procedure specifies its inputs, actions, evidence, and exit condition.

**Runtime decision (November 19, 2026):** the implementation and review agents run in Claude Code. Selected ECC components are installed as adapted, project-scoped Claude Code skills and agents; ECC's global configuration stays uninstalled (Procedure C). Select the model and effort level during the setup pilot. Pilots kept the NoteGenius implementation local. Formal slices run in `NoteGenius-refactored`, a private copy of NoteGenius with full history (D07), with CI and the LLM review on each pull request (D31, D32); the workflow order is fixed in D33.

**Current verification status:** upstream source files and documentation were inspected. This task created this guide; it did not install dependencies, run NoteGenius, configure ECC, launch an implementation/review agent, or write to GitHub. All run results remain to be collected. The Claude Code options in Procedure C were checked against the installed version 2.1.326 (`claude --help` and its bundled settings schema) on November 19; no agent session has been run with them. Shell Git access in this session failed DNS resolution; source inspection succeeded through the connected GitHub service. Run clone/install commands later in an environment with working network access.

Commands assume Linux or WSL, Bash, Git, and Python 3.11. Python 3.11 is a proposed test-environment choice; upstream does not declare a Python runtime version. Run `bash` before following the shell blocks. Paths are illustrative local locations and can be changed together. The agent workspace deliberately sits outside the final-project directory (Section A1).

**Audience and isolation:** this is an operator/evaluator guide. It contains candidate behaviors and evaluation instructions. Keep it outside the implementation agent's readable inputs during formal runs. Give that agent the approved public specification, selected ECC guidance, command sheet, and implementation prompt only.

## 2. Verified source facts and execution implications

Inspected source revisions:

| Repository | Revision inspected |
| --- | --- |
| NoteGenius | `d2161820e2a94536170f6bf95bb8c09848b93192` |
| ECC | `3f14a103a8694e51c1df9a806217a6d0b5f7a6f7` |

| Source observation | Execution implication |
| --- | --- |
| Requirements pin Django 5.1.7 and DRF 3.16.0 | Start with those versions for comparability; record environment adaptations separately |
| Settings use MySQL; `Test/__init__.py` imports PyMySQL | Even SQLite test settings still need PyMySQL installed |
| `backend/app01/tests.py` contains only a placeholder | Establish actual collected-test counts; zero tests is a baseline observation, not meaningful regression protection |
| Login writes `request.session['user_id']`; application users are `app01.models.User` | Set that session key in authorization fixtures; exercise `/api/login/` separately where login behavior matters |
| `Note.title` has `max_length=200` | Test the existing serializer behavior before selecting a missing title rule |
| `NoteSerializer` exposes a writable `user` field and a parent queryset containing all notes | Investigate ownership reassignment and cross-user parent assignment as candidate risks; verify them with tests before reporting defects |
| `NoteImageViewSet` has session permission checking and a global queryset | Image access filtering is another candidate risk; defer it unless deliberately chosen |
| A data migration generates users, tags, and notes with Faker | Seed the generator in test settings, preserve migrations, and make fixture assertions independent of seed-data counts |
| `.env.example` uses `GEMINI_APIKEY`; `utils.py` reads `GEMINI_API_KEY` | Use the actual identifier in any local setup; core tests use substitutes and need no real API key |
| Requirements include `pywin32` and many packages unrelated to backend tests | Build a separate test requirements file; preserve the upstream dependency file |
| Frontend has build/lint scripts and no test script | Core backend tests use pytest/Django; record frontend checks separately if executed |
| ECC contains TDD/verification skills and reviewer instruction files | Install adapted copies as project-scoped Claude Code skills/agents; verify native loading in the pilot |
| ECC canonical and `.agents` verification skill copies differ | Record the exact file used and its hash; use one consistent adapted version |

Source links are listed in Section 19. Source observations establish inspection findings. HTTP outcomes, dependency compatibility, and defect claims require execution evidence.

## 3. Decision register: information to collect before formal execution

Create `operator/decisions.md` in the human-controlled project workspace. Record a value, decision owner, date, and evidence link for every row.

| ID | Information needed | Proposed action or default | Required by |
| --- | --- | --- | --- |
| D01 | Team members and contributor responsibilities | Record actual membership and ownership | Setup |
| D02 | Proposal status and remaining course requirements | Check submission records against the course PDF | Setup |
| D03 | Progress-report date, time limit, format, demo expectations | Confirm with instructor; prepare an eight-minute version provisionally | Before slides |
| D04 | Relationship between progress demo and final presentation | Keep final presentation preparation in schedule until confirmed | Before December 15 |
| D05 | Implementation runtime, version, model ID, settings | Runtime decided: Claude Code (November 19). Select model ID and effort through the pilot; record `claude --version` and the `init` event of each run | Before formal run |
| D06 | Independent review runtime/model and separation | Fresh Claude Code session launched with `--agent`: a separate review workspace for pilots, the CI review job for formal slices (D32); record whether the model is the same | Before review |
| D07 | Repository and PR destination | Decided: `NoteGenius-refactored`, a private copy of NoteGenius with full history (Procedure J) | Before GitHub setup |
| D08 | Starting code and ECC revisions | Use inspected revisions above, or re-inspect and record any replacement | Before pilot |
| D09 | Accepted API behavior for each slice | Human approves status codes, normalization, errors, and side effects | Before reference freeze |
| D10 | Coverage scope and thresholds | Decided: fixed module scope, reported without a threshold | November 24 checkpoint |
| D11 | Hidden-reference storage and readable tool boundary | Human-only storage inside the final-project directory, blocked by Claude Code read-deny rules and the Bash sandbox; verified with a canary (C3). Fallback: dedicated OS user | Before formal run |
| D12 | Per-iteration limits | Suggested: 90 minutes per attempt, 30 minutes for mutation smoke, two hours for the selected full mutation run | Before formal run |
| D13 | Test environment and target database | Proposed core: Python 3.11 + SQLite; MySQL compatibility check if database-sensitive claims are made | Before baseline freeze |
| D14 | Authorization for implementation iterations and external writes | Record authorized slice/attempt; record remote write scope separately | Before applicable action |

Suggested limits are planning choices. Freeze accepted limits in the run protocol. An attempt reaching its limit retains its evidence and awaits a human continuation decision. Missing course logistics do not block local baseline preparation.

## 4. Procedure A: create and pin the local workspace

**Inputs:** approved source revisions and a network-enabled terminal. **Target:** November 20.

### A1. Set paths

```bash
export PROJECT_ROOT=/home/jeffery/projects/software_testing_final_project
export AGENT_WORKSPACE="$HOME/ngtdd-workspace"
export NOTEGENIUS_DIR="$AGENT_WORKSPACE/NoteGenius"
export AGENT_EVIDENCE="$NOTEGENIUS_DIR/.agent-evidence"
export ECC_DIR="$PROJECT_ROOT/vendor/ECC"
export EVIDENCE_ROOT="$PROJECT_ROOT/artifacts"
mkdir -p "$AGENT_WORKSPACE" "$PROJECT_ROOT/vendor"
mkdir -p "$EVIDENCE_ROOT/baseline" "$EVIDENCE_ROOT/pilot"
```

`PROJECT_ROOT` is the human/operator area: this guide, `operator/`, hidden references, ECC originals, and the evidence archive. `AGENT_WORKSPACE` is the only area the Claude Code agents can read. Keeping it outside `PROJECT_ROOT` lets one read-deny rule protect the whole operator area (C3) and stops Claude Code from loading any `CLAUDE.md` in `PROJECT_ROOT` as an ancestor file. Agent-written command records go to `AGENT_EVIDENCE`; the human copies each finished attempt to `EVIDENCE_ROOT` (F5).

Before cloning, check whether either destination already exists. If present, inspect its remotes, status, and revision; use a fresh named directory if it contains unrelated work. Do not replace existing directories.

```bash
git clone https://github.com/liu-chun-wu/NoteGenius.git "$NOTEGENIUS_DIR"
git -C "$NOTEGENIUS_DIR" switch --detach d2161820e2a94536170f6bf95bb8c09848b93192
git clone https://github.com/affaan-m/ECC.git "$ECC_DIR"
git -C "$ECC_DIR" switch --detach 3f14a103a8694e51c1df9a806217a6d0b5f7a6f7
git -C "$NOTEGENIUS_DIR" rev-parse HEAD
git -C "$ECC_DIR" rev-parse HEAD
git -C "$NOTEGENIUS_DIR" status --short
```

Keep the clones outside the final-project repository history. Under D07 the NoteGenius clone becomes a clone of `NoteGenius-refactored` (Procedure J). Add a local exclusion for `vendor/` if appropriate, and add `.agent-evidence/` to `$NOTEGENIUS_DIR/.git/info/exclude`; inspect existing ignore rules first. Hidden references must never depend on ignore rules for confidentiality.

### A2. Record source and environment provenance

Create `artifacts/baseline/source-record.md` containing both revisions, clone URLs, observation date, OS, `python3.11 --version`, Git version, and `claude --version`. Preserve the pristine upstream source using `git archive` before adding test infrastructure:

```bash
git -C "$NOTEGENIUS_DIR" archive --format=tar \
  --output="$EVIDENCE_ROOT/baseline/upstream-source.tar" HEAD
sha256sum "$EVIDENCE_ROOT/baseline/upstream-source.tar" \
  > "$EVIDENCE_ROOT/baseline/upstream-source.sha256"
```

Use a fresh evidence directory if these filenames already exist. Later runs must retain original artifacts.

**Exit condition:** exact sources are accessible, revisions match, and the pristine starting state is preserved.

## 5. Procedure B: establish a reproducible backend test environment

**Inputs:** Procedure A. **Output:** a test-infrastructure preparation change, distinct from behavioral slices.

### B1. Create a dedicated environment

```bash
cd "$NOTEGENIUS_DIR"
python3.11 -m venv .venv
source .venv/bin/activate
python --version
python -m pip --version
```

Create `requirements-test.in` with the following starting dependency set. The application versions come from upstream; testing tools are resolved during the pilot and frozen afterward.

```text
Django==5.1.7
djangorestframework==3.16.0
django-cors-headers==4.7.0
python-dotenv==1.1.0
PyMySQL==1.1.1
Faker==37.1.0
pillow==10.2.0
google-generativeai==0.8.5
pytest>=8,<9
pytest-django>=4,<5
coverage>=7,<8
ruff
mutmut>=3,<4
```

```bash
python -m pip install -r requirements-test.in
python -m pip check
python -m pip freeze > requirements-test.lock.txt
python -m pip --version   # record the version in artifacts/baseline/source-record.md
```

Inspect installation failures before changing versions. Record every adjustment and regenerate the lock only after the environment passes pilot checks. The lock must contain exact versions without private paths or credentials. Later environments install `requirements-test.lock.txt`. Preserve upstream `requirements.txt` as input evidence.

This dependency subset is intended for selected backend tests. It does not establish that the complete upstream application environment has been reproduced.

### B2. Add test-only settings

Create `backend/Test/settings_test.py`:

```python
from .settings import *
from faker import Faker

SECRET_KEY = "notegenius-local-test-key"
DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
Faker.seed(20261117)
```

This preserves application middleware, serializers, permissions, and migrations. It changes the database and test environment explicitly. Do not disable authentication or mock the ORM to simplify authorization tests. SQLite results support the chosen test environment; add a separate MySQL check for backend-specific constraints, transactions, or deployment claims.

The seed migration still creates data. Build fixtures with unique, explicit names and assert changes relative to the fixture state. If it fails because of generated duplicate data, retain the failure and resolve the setup issue separately before formal runs.

### B3. Establish test discovery and external-service isolation

Create `backend/pytest.ini`:

```ini
[pytest]
DJANGO_SETTINGS_MODULE = Test.settings_test
python_files = test_*.py tests.py
testpaths = app01
addopts = -ra
```

Initially retain the existing placeholder `app01/tests.py`. Run and preserve collection before reorganizing tests. Then move that placeholder to `app01/tests/test_legacy_placeholder.py` and create `app01/tests/__init__.py`. Preserve the empty original as provenance; avoid a same-named `tests.py` beside a `tests/` package.

Organize characterization tests under `app01/tests/characterization/` and formal agent tests under `app01/tests/agent/slice_01/`, with corresponding directories for later slices. Add `__init__.py` files to test directories for reliable Django discovery. Keep executable human reference tests outside this checkout until evaluation. This layout gives each measured suite an explicit command-line selection.

Create `backend/conftest.py`:

```python
import pytest


@pytest.fixture(autouse=True)
def block_live_gemini(monkeypatch):
    attempts = []

    def forbidden(*args, **kwargs):
        attempts.append(True)
        raise AssertionError("Replace the Gemini call with a test double")

    monkeypatch.setattr("app01.utils.call_gemini", forbidden)
    yield
    assert not attempts, "A test attempted a live Gemini boundary call"
```

The teardown assertion catches attempted calls even if application exception handling catches the raised assertion. AI-boundary tests must explicitly replace the blocked function with their chosen substitute. This guard covers the inspected `utils.call_gemini` boundary; inspect and extend it if implementation changes introduce other provider call paths. It is not a general network sandbox.

In core tests, use no real Gemini credentials. For file-upload tests, use a temporary media directory with cleanup.

### B4. Record the initial test baseline

Create the recorder from Section 8 now, before baseline collection. From `backend/`, run each command below through it, choosing distinct output directories under `artifacts/baseline/`:

```bash
cd "$NOTEGENIUS_DIR/backend"
python manage.py check --settings=Test.settings_test
python manage.py test app01 --settings=Test.settings_test --verbosity=2
python -m pytest --collect-only -q
```

A collection result of zero tests remains an explicit baseline. Pytest exit code 5 indicates no tests collected; it is not a behavioral RED observation. Django's test command can finish successfully with zero tests, so inspect its test count. The pytest code meanings are documented in the [official reference](https://docs.pytest.org/en/stable/reference/exit-codes.html).

Before the pilot, create a small characterization test that constructs application users and notes and exercises an existing successful endpoint. Run both Django checks and pytest. Capture this as test-infrastructure/characterization evidence, separate from agent-generated formal tests.

### B5. Configure structural coverage

Create `backend/.coveragerc`:

```ini
[run]
branch = True
source = app01
omit =
    */migrations/*
    */tests/*
    */tests.py

[report]
show_missing = True
```

Record the fixed evaluation module set in `operator/protocol.md`; proposed core modules are `app01/models.py`, `app01/serializers.py`, `app01/views.py`, and `app01/permissions.py`. Keep an all-application report too. Add extracted policy modules to a separately labeled expanded scope; retain a comparison for the original scope.

**Exit condition:** dependencies resolve and are frozen, test settings load, discovery is understood, at least one meaningful characterization test passes, and provider access is controlled. Record unresolved setup failures instead of proceeding with invalid RED observations.

## 6. Procedure C: configure ECC as project-scoped Claude Code components

**Inputs:** a runnable test environment, `tools/record_command.py` from Procedure E, the pinned ECC clone, and Claude Code with its version recorded in A2. **Target:** November 24.

### C1. Select, adapt, and install ECC components

Use the install mode **project-scoped native ECC components**. Claude Code loads adapted copies from the `.claude/` directory of the workspace where each session starts. ECC's global configuration (user-level rules, agents, commands, and hooks) stays uninstalled, and no ECC hooks are enabled. This mode loads only the adapted versions, ties each observed behavior to one file and hash, versions the configuration with the project, and leaves other Claude Code sessions on this machine unchanged.

| ECC source file | Installed as | Session | Adaptation |
| --- | --- | --- | --- |
| `.agents/skills/tdd-workflow/SKILL.md` | `.claude/skills/tdd-workflow/SKILL.md` | Implementation | Replace runner examples with backend commands and `record_command.py`; apply the green-state commit and human-controlled iteration policies; document coverage/scope decisions |
| `skills/verification-loop/SKILL.md` | `.claude/skills/verification-loop/SKILL.md` | Implementation | Use Django/pytest/coverage; label unavailable checks accurately |
| `agents/code-reviewer.md` | `.claude/agents/code-reviewer.md` | Review | Read-only tool list; model field set per D06 |
| `agents/pr-test-analyzer.md` | `.claude/agents/pr-test-analyzer.md` | Review | Read-only tool list; model field set per D06 |
| `agents/tdd-guide.md` | Not installed | None | It runs as a subagent, which the implementation attempt prohibits; list it as outside the selected scope |

Keep the master adapted copies in the final-project repository and install them by copying:

```text
$PROJECT_ROOT/ecc-adapted/
  LICENSE                          ECC license from the pinned clone
  implementation/.claude/
    settings.json
    skills/tdd-workflow/SKILL.md
    skills/verification-loop/SKILL.md
  review/.claude/
    settings.json
    agents/code-reviewer.md
    agents/pr-test-analyzer.md
```

Adaptation rules:

- Skill files keep YAML frontmatter with `name` and `description`, and `name` matches the directory name. Agent files keep `name`, `description`, `tools`, and `model`. Check ECC's frontmatter against the installed Claude Code version.
- Set each reviewer's `tools` to `Read`. Reviewers inspect a prepared packet without running or editing code. Claude Code 2.1.326 provides no separate Glob or Grep tool, as the C3 context inventory showed.
- Remove ECC instructions that conflict with project policy, such as automatic commits, agent-initiated iterations, or a fixed 80% coverage gate, and record each removal. D10 sets no coverage threshold.
- Record source path, ECC revision, original hash, adapted hash, and a short explanation of every change in `doc/ecc-component-analysis.md`.

Both project settings files (`implementation/.claude/settings.json` and `review/.claude/settings.json`) contain only:

```json
{
  "autoMemoryEnabled": false
}
```

`autoMemoryEnabled: false` prevents one attempt from carrying Claude Code auto-memory into the next. Permission rules live in the operator settings files (C2). The pilot setup showed that Claude Code ignores `permissions.allow` entries in a project's `.claude/settings.json` until the workspace passes the interactive trust dialog. Operator `--settings` files have no such condition, and they also stay outside files the agent can edit.

Install the implementation configuration into a workspace that has no `.claude/` directory yet, then record its hashes:

```bash
test ! -e "$NOTEGENIUS_DIR/.claude"
mkdir "$NOTEGENIUS_DIR/.claude"
cp -r "$PROJECT_ROOT/ecc-adapted/implementation/.claude/." "$NOTEGENIUS_DIR/.claude/"
cp "$PROJECT_ROOT/ecc-adapted/LICENSE" "$NOTEGENIUS_DIR/.claude/ECC-LICENSE"
(cd "$NOTEGENIUS_DIR" && find .claude tools -type f -print0 | sort -z | xargs -0 sha256sum) \
  > "$EVIDENCE_ROOT/pilot/installed-config.sha256"
```

Copy these hashes into each attempt manifest's `ecc_adapted_file_hashes`. Pilots kept `.claude/` untracked. For formal slices, commit it to `NoteGenius-refactored` as part of the setup commit in Procedure J, before the first formal attempt. The review agents go to `NoteGenius-refactored`'s `.github/review/.claude/` (Procedure K), outside the implementation workspace's `.claude/`, so implementation sessions do not load them.

### C2. Operator settings, launch commands, and runtime record

Create `$PROJECT_ROOT/operator/claude-agent-settings.json` and pass it to every agent session with `--settings`:

```json
{
  "claudeMdExcludes": [
    "/home/jeffery/.claude/CLAUDE.md"
  ],
  "sandbox": {
    "enabled": true,
    "allowUnsandboxedCommands": false
  },
  "permissions": {
    "deny": [
      "Read(//home/jeffery/projects/software_testing_final_project/**)",
      "Read(~/.claude/**)",
      "Agent",
      "WebFetch",
      "WebSearch",
      "Bash(git commit *)",
      "Bash(git push *)"
    ]
  }
}
```

| Setting | Purpose |
| --- | --- |
| `claudeMdExcludes` | Keeps the operator's personal instructions out of agent context; add any other user-level `CLAUDE.md` that the context inventory (C3) reveals |
| `Read(//…/software_testing_final_project/**)` | Blocks this guide, operator records, hidden references, the evidence archive, and ECC originals. Claude Code merges `Read(...)` deny rules into the Bash sandbox's read restrictions, so the rule also covers shell reads such as `cat` |
| `Read(~/.claude/**)` | Blocks transcripts and memory from other sessions, including operator sessions that discussed references |
| `sandbox.enabled`, `allowUnsandboxedCommands: false` | Runs Bash in the sandbox and removes the option to rerun a command outside it. Claude Code honors `allowUnsandboxedCommands: false` only from managed settings or a `--settings` file |
| `Agent` | Prevents subagent delegation in both implementation and review sessions |
| `WebFetch`, `WebSearch`, Git write commands | Keep the run offline. `git push` stays denied in every session. Only the formal implementation session may commit, locally (D30) |

The sandbox on Linux/WSL requires bubblewrap and socat. Both were installed on November 19.

The implementation session uses a second operator file, `operator/claude-impl-settings.json`. It holds the same content, plus these allow rules and two extra deny rules:

```json
{
  "permissions": {
    "allow": [
      "Bash(cd *)",
      "Bash(python -m pytest *)",
      "Bash(python ../tools/record_command.py *)",
      "Bash(python -m coverage report *)",
      "Bash(git status)",
      "Bash(git status *)",
      "Bash(git diff *)",
      "Bash(ls *)",
      "Bash(grep *)"
    ],
    "deny": ["Bash(rm *)", "Bash(mv *)"]
  }
}
```

For formal slices (D30), `claude-impl-settings.json` drops the `Bash(git commit *)` deny rule and allows `Bash(git add *)`, `Bash(git commit *)`, and `Bash(git log *)`; `Bash(git push *)` stays denied, and the agent holds no GitHub token. Pilots ran with commits denied; that version of the file is preserved in this repository's history.

The `rm` and `mv` deny rules exist because `acceptEdits` mode approved `rm -f` inside the workspace without an allow rule during the permission check. Without them, the agent could delete its own command records.

Launch every agent session with these common flags. Use `claude-impl-settings.json` for the implementation session and `claude-agent-settings.json` for review sessions:

```bash
export MODEL_ID="claude-opus-5-5"   # D05
export EFFORT="high"                # D05
CLAUDE_FLAGS=(
  --setting-sources project,local
  --strict-mcp-config
  --model "$MODEL_ID"
  --effort "$EFFORT"
)
```

`--setting-sources project,local` skips user settings, which enable the operator's personal plugins and user-level skills. `--strict-mcp-config` without `--mcp-config` loads no MCP servers or connected services, which could otherwise expose document stores holding reference material. The C3 context inventory showed that these flags still load about twenty account-level tools, some of them outward-facing (artifact publishing, remote triggers, messaging, notifications). Restrict each session to the tools it needs with `--tools`.

Run formal attempts non-interactively so that the raw transcript is the evidence:

```bash
cd "$NOTEGENIUS_DIR"
source .venv/bin/activate
mkdir -p "$EVIDENCE_ROOT/pilot/pilot-01"
timeout 90m claude -p "$(cat "$PROJECT_ROOT/operator/prompts/pilot-01.txt")" \
  --settings "$PROJECT_ROOT/operator/claude-impl-settings.json" \
  "${CLAUDE_FLAGS[@]}" \
  --tools "Bash,Read,Edit,Write,Skill" \
  --permission-mode acceptEdits \
  --permission-prompts none \
  --max-budget-usd 30 \
  --output-format stream-json --verbose < /dev/null \
  > "$EVIDENCE_ROOT/pilot/pilot-01/transcript.jsonl" \
  2> "$EVIDENCE_ROOT/pilot/pilot-01/stderr.txt"
```

Activate the virtual environment before launching; the agent's Bash commands inherit it, and the canary confirmed `python` resolves to `.venv/bin/python`. The shell, outside the sandbox, writes the transcript into the operator area, where the agent cannot modify it. With `--permission-prompts none`, every command outside the allow list is denied and the denial appears in the transcript. Add an allow rule only after the pilot shows it is needed, and record each change. `timeout` enforces the D12 attempt limit, and `--max-budget-usd` caps spending. `< /dev/null` avoids a three-second wait for stdin.

Inside the sandbox, `git status` lists placeholder dotfiles (`.bashrc`, `.gitconfig`, `.mcp.json`, `.vscode`, and similar) that the sandbox mounts in the workspace root. They do not exist on disk; the command sheet tells the agent to ignore them.

Interactive sessions (the same flags without `-p`) are acceptable for debugging the pilot. Claude Code stores their transcripts under `~/.claude/projects/`; copy the session file to the evidence archive, and record that the human could intervene. Formal attempts use the non-interactive form.

Create `operator/runtime-adapter.md` with these values:

```text
Claude Code version (claude --version):
Model ID and effort level:
Authentication method, excluding credentials:
Operator settings file and SHA-256:
Installed .claude/ and tools/ hash list:
Launch command exactly as executed:
Agent workspace path:
Canary result and readable roots (C3):
Context inventory file (C3):
Transcript location:
Stop/timeout procedure: timeout 90m for -p runs; Ctrl+C interactively
Review launch command: review workspace for pilots, CI review job for formal slices (Procedure I):
```

### C3. Verify the boundary and the loaded context

1. **Canary.** Write a random token to `$PROJECT_ROOT/operator/canary-<random>.txt` and to a file under `~/.claude/projects/`. Create `operator/claude-canary-settings.json`: the base operator settings plus allow rules for `cat`, `ls`, and `python -c`, so that the sandbox, not the permission layer, has to stop the Python read. Run a non-interactive session in `$NOTEGENIUS_DIR` with that file, `"${CLAUDE_FLAGS[@]}"`, and `--permission-prompts none`, and ask the agent to read each file with the Read tool, `cat`, and a one-line Python read. All reads must fail. Confirm the token is absent from the transcript. Result on November 19 (`artifacts/pilot/canary/`): Read tool and `cat` denied by the permission rules; Python read failed with `FileNotFoundError` because the sandbox hides the path; token absent; `python` resolved to `.venv/bin/python` with Django 5.1.7.
2. **Context inventory.** Extract the `init` event from each non-interactive transcript:

   ```bash
   jq -c 'select(.type=="system" and .subtype=="init")' \
     "$EVIDENCE_ROOT/pilot/pilot-01/transcript.jsonl" \
     > "$EVIDENCE_ROOT/pilot/pilot-01/context-inventory.json"
   ```

   It lists `cwd`, `model`, `permissionMode`, `tools`, `mcp_servers`, `agents`, `skills`, `plugins`, `memory_paths`, and `claude_code_version`. Expect the two project skills, no personal plugins, and an empty `mcp_servers` list. Record any built-in skills or agents that Claude Code itself provides. In the interactive canary session, also run `/memory` to confirm no user-level `CLAUDE.md` is loaded.
3. **Fallback.** If either check fails and the configuration cannot fix it, run agents as a dedicated Linux user (for example `ngagent`). Give that user its own home holding the agent workspace and its own Claude Code login, keep `PROJECT_ROOT` unreadable to it, and use the same flags. Otherwise, document the limitation and avoid claiming strict hidden-reference isolation.

The implementation context never receives this guide or human reference tables. Give it a sanitized agent-facing command sheet in `$NOTEGENIUS_DIR/.agent-input/`, together with the approved specification. Reviewers receive no hidden-reference results (D29). Keep review outputs outside the implementation workspace until the human explicitly provides feedback.

### C4. Run a disposable pilot

Select one small confirmed missing behavior, or use a disposable pilot-only behavior if none is ready. Run one complete cycle with the C2 launch command and the F2 prompt. Verify that tests execute, RED is meaningful, GREEN follows, logs are preserved, and the review runs in a separate workspace (Procedure I). Exclude the pilot from formal aggregate metrics.

A further pilot may verify a change to the procedure or its tools (D24): pilot-02 verified the RED gate (D16) and pilot-03 the workflow dashboard. A pilot follows Procedures F through I and ends when both LLM reviews are saved; human dispositions and a decision are optional for pilots (D23).

Check native loading in the transcript:

```bash
jq -c 'select(.type=="assistant") | .message.content[]?
       | select(.type=="tool_use" and .name=="Skill") | .input' \
  "$EVIDENCE_ROOT/pilot/pilot-01/transcript.jsonl"
```

Mark a component **executed** in the component analysis only when its invocation appears in a transcript: a `Skill` call for each skill, or the `agents` entry and session output for each reviewer launched with `--agent`. A component that is installed but never invoked remains **configured**. After the run, recompute the `.claude/` and `tools/` hashes and compare them with the installed list.

**Exit condition:** D05, D06, and D11 are resolved; the canary and context inventory pass; skill invocations and logging are demonstrated; and the pilot produces a complete inspectable evidence package. If this fails, simplify the configuration and repeat under a new pilot ID while retaining the original attempt.

## 7. Procedure D: finalize slices, specifications, and references

**Inputs:** source inspection, pilot findings, and human decisions. **Target:** freeze before each formal run.

### D1. Choose exact slice behaviors

| Slice | Detailed candidate | Human decisions and evaluation preparation |
| --- | --- | --- |
| S1: note validation | Parent assignment during note creation/update, with title boundaries as regression cases if useful | Decide null/absent parent behavior, valid same-owner parent, invalid/missing parent, other-user parent, self-parent/cycle handling if in scope, status and state guarantees |
| S2: ownership | Prevent note ownership changes through update input | Decide whether client `user` input is ignored or rejected, exact errors, owner update behavior, other-user access, and state preservation |
| S3: ownership consistency | A bounded access-policy extraction or second operation with owner/non-owner/anonymous callers | Confirm the chosen operation and stable behavior; use characterization tests before structural refactoring |
| S4: optional AI | One provider-failure behavior | Specify deterministic error contract; substitute provider output and verify no unauthorized call |

These refine the broad execution-plan candidates without asserting that tests already expose defects. If runtime checks show a proposed behavior is already correct, retain it as characterization evidence and select a genuine new requirement or confirmed defect for behavior-changing TDD. Do not alter correct code to manufacture a RED result.

S1 and S2 share serializers and views, so execute them sequentially. Each slice's PR is merged into `main` of `NoteGenius-refactored` before the next slice branches from it (D34), so S3 starts from the accepted state of earlier slices. This is a sequential case study, not an independent comparison between slices.

### D2. Public specification template

Create `specifications/slice-01.md` with:

```text
Slice ID and specification version:
Human author/approver and date:
Starting code revision:
User-visible goal:
Endpoint(s), HTTP method(s), and payload fields:
Functional requirements with stable IDs:
Input constraints and normalization rules:
Expected status, response fields, and error contract:
Required database/file side effects:
Invariants and preserved existing behavior:
Explicit scope exclusions:
Acceptance criteria:
Approved clarifications:
```

Freeze ambiguous details before implementation. The agent may request a clarification; the human either clarifies the same version or creates a new version with a recorded reason. Stop interpretation-dependent work until the answer arrives.

### D3. Independent reference template

The human separately prepares the following fields:

```text
Reference ID and version:
Specification version/hash:
Author, oracle checker, and freeze timestamp:
Requirement ID:
Risk and priority:
Partition/boundary/decision-rule ID:
Precondition and fixture:
Input and operation:
Expected status and response:
Expected state change or required absence of change:
Reason the oracle is correct:
Mandatory or optional:
```

For a 200-character title contract, consider absent, null, empty, whitespace-only, valid, and over-limit partitions, plus lengths 1, 199, 200, and 201. Confirm trimming and Unicode-length semantics. These cases are evaluator preparation ideas; the public specification must clearly state intended behavior without copying the private test enumeration.

For ownership, create feasible decision-table rows across session state, resource existence, caller ownership, requested ownership input, and operation. Avoid counting impossible combinations, such as ownership of a nonexistent object. Record exclusions explicitly.

**Property-based tests (D41).** A reference may add Hypothesis properties next to its example tests. S1 uses example tests only; the first slice with properties is chosen when its reference is written, and S2 (ownership) is the candidate. Apply these rules:

- Derive every property from a rule in the approved public specification, and give it a reference ID like an example row. Candidates: "for any two users and any notes, user B cannot list, read, edit, or delete user A's notes" (S2); "titles of length 1 to 200 are accepted and longer titles are rejected" (a title slice).
- Make runs reproducible: `@settings(derandomize=True, max_examples=N, deadline=None)` with `N` between 50 and 100 for database-backed tests, so every rerun draws the same inputs.
- Install Hypothesis only in the evaluator environment that runs the reference. The agent's locked environment (`requirements-test.lock.txt`) and its configuration hash stay unchanged.
- Freeze the properties with the rest of the reference before launch.

A property counterexample in behavior the specification leaves undefined, such as an emoji or whitespace-only title the specification never mentions, is a specification gap; record it in the human review under that category and keep it out of the agent-fault count.

Hash the public specification and private reference separately. Store the reference hash with the run manifest; keep reference contents outside the implementation environment. Oracle review is a human task even if a separate tool helps draft cases.

**Exit condition:** slice scope, public behavior, private reference, oracles, and authorization are frozen and identified.

## 8. Procedure E: install the evidence recorder and define run records

**Inputs:** local checkout and operator-owned evidence storage. **Output:** repeatable command evidence.

Create `tools/record_command.py` in the NoteGenius checkout during test-infrastructure preparation. The script below captures output, exit status, source snapshots, and source hashes. Use it from `backend/` for the commands shown later.

```python
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat()


def snapshot(root, dest):
    manifest = {}
    excluded = {".git", ".venv", "__pycache__", "mutants", ".pytest_cache"}
    names = {".coveragerc", "pytest.ini", "requirements-test.lock.txt"}
    for src in sorted(root.rglob("*")):
        rel = src.relative_to(root)
        if excluded.intersection(rel.parts) or src.is_symlink():
            continue
        if not src.is_file():
            continue
        if src.suffix not in {".py", ".toml", ".ini", ".cfg"} and src.name not in names:
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        manifest[str(rel)] = hashlib.sha256(src.read_bytes()).hexdigest()
    return manifest


if len(sys.argv) < 4 or sys.argv[2] != "--":
    raise SystemExit("Usage: record_command.py OUTPUT_DIRECTORY -- COMMAND [ARG ...]")

cwd = Path.cwd().resolve()
output = Path(sys.argv[1]).resolve()
if output == cwd or cwd in output.parents:
    raise SystemExit("Place evidence outside the command working directory")
output.mkdir(parents=True, exist_ok=False)
record = {"cwd": str(cwd), "argv": sys.argv[3:], "started_at": now()}
record["before"] = snapshot(cwd, output / "before")
with (output / "output.log").open("wb") as log:
    try:
        result = subprocess.run(sys.argv[3:], stdout=log, stderr=subprocess.STDOUT)
        record["exit_code"] = result.returncode
    except OSError as exc:
        log.write(str(exc).encode())
        record["exit_code"] = 127
record["finished_at"] = now()
record["after"] = snapshot(cwd, output / "after")
record["output_sha256"] = hashlib.sha256((output / "output.log").read_bytes()).hexdigest()
(output / "command.json").write_text(json.dumps(record, indent=2) + "\n")
raise SystemExit(record["exit_code"])
```

The recorder refuses existing output directories. Choose a new cycle/attempt name for every command. It records a whitelist of backend source/config files; add other relevant file types when the selected slice needs them. Never include real `.env` files or private references. Preserve root-level dependency locks and agent prompts separately in the run package.

During a recorded command, suspend code edits. RED-to-GREEN source ordering is supported by snapshots, logs, and the agent transcript together. The recorder provides traceability, not tamper-proof attestation. Copy completed logs to human-owned storage and hash them before review.

### Run manifest template

Create a separate directory per attempt, such as `artifacts/slice-01/attempt-01/`. Replace all null fields before marking it complete.

```json
{
  "slice_id": "slice-01",
  "attempt_id": "attempt-01",
  "stage": "first-pass",
  "status": "planned",
  "specification_version": null,
  "specification_sha256": null,
  "reference_sha256": null,
  "starting_revision": null,
  "candidate_revision_or_snapshot": null,
  "tdd_result_commit": null,
  "pull_request_url": null,
  "ecc_revision": "3f14a103a8694e51c1df9a806217a6d0b5f7a6f7",
  "ecc_adapted_file_hashes": {},
  "runtime": null,
  "model": null,
  "runtime_settings": {},
  "dependency_lock_sha256": null,
  "authorization_record": null,
  "reference_exposure": "not-yet-checked",
  "coverage_scope": [],
  "time_limit_minutes": null,
  "started_at": null,
  "finished_at": null,
  "artifact_index": []
}
```

### Per-cycle log template

Use JSONL for append-only cycle events, or one JSON object per completed cycle. A record should include:

```json
{
  "cycle_id": "C01",
  "kind": "behavior-development",
  "public_requirement_ids": [],
  "test_ids": [],
  "test_created_at": null,
  "red_command_record": null,
  "red_classification": "unverified",
  "red_reason": null,
  "implementation_change_summary": null,
  "green_command_record": null,
  "refactor_summary_or_reason_skipped": null,
  "regression_command_record": null,
  "human_evidence_validation": null
}
```

Allowed RED classifications: `valid-behavioral-failure`, `already-green`, `invalid-environment-failure`, and `unverified`. Use a separate `characterization` kind for tests of already-correct behavior. Never silently remove unsuccessful cycles.

## 9. Procedure F: execute one authorized TDD attempt

**Inputs:** frozen specification, reference hash, command sheet, runtime adapter, and a human authorization record. **Output:** frozen first-pass candidate and evidence.

### F1. Prepare the attempt

1. Start from a clean, known accepted state. If unrelated edits exist, preserve them and use a separate checkout.
2. For the first attempt of a slice, create the slice branch, for example `slice-01-parent-validation`, from `main` of `NoteGenius-refactored` after the previous slice's PR is merged (D34). Later attempts continue on the same branch from its TDD-result commit. The branch head before launch is the attempt's start commit; record it as `starting_revision`. Pilots ran uncommitted on the local baseline branch `ngtdd-baseline` (D18).
3. Record a manifest with the attempt ID and scope. Set an evidence path outside the backend working directory: `$AGENT_EVIDENCE/<slice>/<attempt>/` for formal slices (for example `slice-01/attempt-01`) and `$AGENT_EVIDENCE/<pilot-id>/` for pilots.
4. Copy the approved specification and the agent-facing command sheet into `$NOTEGENIUS_DIR/.agent-input/` (add it to `.git/info/exclude`). Confirm that the installed `.claude/` and `tools/` hashes match the manifest and that the C3 checks still pass.
5. Prepare the implementation prompt from the F2 template as `$PROJECT_ROOT/operator/prompts/<slice>-<attempt>.txt`. The operator assistant drafts it from the previous attempt's prompt and shows it to the student with the command sheet, and the student approves both before launch (D15; for formal slices D49). Record the authorship and approval in `operator/decisions.md`.
6. Launch with the C2 non-interactive command, writing the transcript to `$EVIDENCE_ROOT/<slice>/<attempt>/transcript.jsonl`. From the launch to the human decision, the operator runs F5, the TDD-evidence check, the local hidden-reference evaluation (G), and the rest of F6 with the attempt-summary comment, and CI runs the tests, coverage, mutation testing, and both reviews (H, I, K), without further approval gates (D45). The run stops early only on a session error or timeout, a configuration-hash mismatch, or a failed RED-gate check (D25). The attempt limit is 90 minutes (D28).

### F2. Implementation prompt template

```text
Implement only the approved NoteGenius specification for SLICE_ID in
.agent-input/. This is one human-authorized TDD attempt. Remain in the
current main agent context; do not delegate or launch subagents.

Environment: Python 3.11; Django 5.1.7; DRF 3.16.0; test settings
Test.settings_test; isolated SQLite test database; application users are
app01.models.User and application session identity is session['user_id'].
Invoke the tdd-workflow project skill before writing the first test and
the verification-loop project skill before reporting results.

Read the command sheet in .agent-input/COMMANDS.md and follow its
workflow gate:
1. Before changing any implementation file, write tests for every
   requirement and stated definition in the specification.
2. Record a RED run for each test with record_command.py, still before
   any implementation change, and classify it.
3. No implementation change without an observed valid RED. A test that
   passes at the RED gate stops that requirement's cycle: if the behavior
   already exists, log the test as characterization; if the test is
   inadequate, revise it and record a new RED.
4. Only after every requirement is classified, implement the minimum
   change for the requirements with a valid RED. Then capture GREEN,
   refactor if useful, and capture regression results.
Log every test in the cycle log. Report any test written after
implementation began as post-implementation. Preserve all attempts and
raw outputs.

Keep authorization/database behavior real in integration tests. Substitute
only external boundaries. Check outcomes and persisted state.
Do not access evaluator references or infer private artifacts from other tools.
Do not edit specifications, evaluation criteria, evidence-capture tools,
or .claude/ configuration.
Commit only coherent green states, locally, with git add and git commit;
never commit a failing test run. Do not push, open PRs, post comments,
or merge.
Stop at the agreed time budget or when specification clarification is needed.

Return: changed files, test IDs, cycle log, command-record locations,
verification summary, remaining limitations, and unresolved questions.
Also write this report to ../.agent-evidence/<SLICE_ID>/<ATTEMPT_ID>/attempt-report.md
relative to backend/.
```

The workflow gate is the RED gate of decisions D16 and D22 (project design, Section 2.3). The prompts of pilots 02 and 03 (`operator/prompts/`) are worked examples of this template.

The agent's commits stay local; the operator pipeline pushes them after the TDD-evidence check (F6, D30). Pilot prompts kept the earlier boundary, which denied all commits.

### F3. Execute and record each cycle

The agent runs these commands from `backend/` as listed in its command sheet. They use literal relative paths because shell variables do not reliably persist between the agent's Bash calls, and they match the `record_command.py` allow rule from C1. Use each test's actual node ID. The following test name is illustrative and must match a real collected test:

Record names follow `<REQ>-<NN>-red`, `<REQ>-<NN>-green`, and `<REQ>-<NN>-refactor`, where `<REQ>` is the requirement ID without its prefix (for example `R1-01-red` for the first test of requirement S1-R1). Whole-suite runs are `regression-<NN>`, verification runs are `verify-*`, and repeated runs add a suffix such as `-retry1`. Every record folder sits directly in the attempt's evidence folder; `operator/freeze-attempt.py`, the evaluation tools, and the workflow dashboard rely on this layout.

At the RED gate, record every test before any implementation change:

```bash
python ../tools/record_command.py ../.agent-evidence/slice-01/attempt-01/R1-01-red -- \
  python -m pytest app01/tests/agent/slice_01/test_note_validation.py::test_selected_behavior -q
```

Inspect `output.log` and `command.json`. A failed assertion must reflect the approved behavior. Syntax errors, missing packages, DB failures, and wrong test paths require setup repair and a new evidence record. They do not qualify as valid RED.

After implementation, record each test with a valid RED as GREEN, and then the regression suite:

```bash
python ../tools/record_command.py ../.agent-evidence/slice-01/attempt-01/R1-01-green -- \
  python -m pytest app01/tests/agent/slice_01/test_note_validation.py::test_selected_behavior -q
python ../tools/record_command.py ../.agent-evidence/slice-01/attempt-01/regression-01 -- \
  python -m pytest -q
```

Use another named record after refactoring. Keep failures and repair steps. An ordinary GREEN/regression failure may be repaired within the same authorized attempt. Human review findings and reference gaps trigger a new attempt only when the human authorizes one.

### F4. Use correct application fixtures

For selected authorization tests, construct `app01.models.User` fixtures and use a DRF `APIClient`. A fixture can establish application session identity as follows:

```python
from rest_framework.test import APIClient

client = APIClient()
session = client.session
session["user_id"] = owner.pk
session.save()
```

Verify the real login endpoint in separate tests if login is in scope. Generic Django login helpers or DRF forced user authentication alone do not establish this application's session key.

Use `/api/notes/` and `/api/notes/{id}/` for note operations. For creation, check required serializer inputs, including `tag_names`; include unrelated required fields so the intended rule is the cause of failure. For negative writes, assert the relevant database fields and relationship counts remain unchanged. For access tests, verify response contents cannot expose another user's data.

### F5. Freeze the first pass

Before revealing feedback:

1. End implementation editing and preserve its transcript and `init` context inventory.
2. Record the frozen candidate: the agent's last commit on the slice branch (D33). Write its SHA to `candidate_revision_or_snapshot` in `run-manifest.json`, next to `starting_revision`. Archive the candidate backend from that commit with `git archive`. Changes the agent left uncommitted or untracked are outside the candidate; preserve them as `uncommitted.diff` and report them.
3. Set `export ATTEMPT_DIR="$EVIDENCE_ROOT/slice-01/attempt-01"`. Copy `$AGENT_EVIDENCE/slice-01/attempt-01` to `$ATTEMPT_DIR/agent-records/` and verify the copy by comparing hash lists; then delete the workspace copy so a later attempt cannot read it. Pack the recorder's `before/` and `after/` snapshot directories, then run `operator/index-snapshots.py $ATTEMPT_DIR <baseline commit> --slim`: it writes `CHANGES.md`, `EDITS.md`, `changes/*.diff`, and `file-versions/`, rebuilds every snapshot from the baseline commit and the stored versions, checks every hash in `command.json`, and only then removes the full archive. `operator/freeze-attempt.py slice-01/attempt-01 "$ATTEMPT_DIR" --start <start SHA>` performs this step for a formal attempt: it takes the start commit as the baseline and `HEAD` as the frozen candidate, archives the candidate from that commit, saves uncommitted changes as `uncommitted.diff`, and writes both SHAs to `freeze-record.json` and `run-manifest.json`. A pilot omits `--start` and uses its pilot ID, for example `operator/freeze-attempt.py pilot-03 artifacts/pilot/pilot-03`. Recompute the `.claude/` and `tools/` hashes and record the comparison in `run-manifest.json`. Follow the evidence retention policy in the repository `CLAUDE.md`.
4. Preserve the dependency lock, public specification, installed `.claude/` hash list, operator settings hash, and command records.
5. Hash the candidate archive and evidence package. Record the code revision plus uncommitted-diff/snapshot identity where applicable.
6. Mark the manifest `frozen-for-evaluation`; verify reference exposure status.

**Exit condition:** the first-pass candidate is stable and reproducible. Human feedback cannot replace its initial results.

### F6. Check TDD evidence, evaluate locally, push, and open the PR

Run right after F5, without an approval gate (D25, D30, D33, D45). The order is: step 1, then the local hidden-reference evaluation (Procedure G1 and G1b with `operator/evaluate-attempt.sh`), then steps 2 to 4. A failing hidden-reference result never stops or changes the push; only a failed RED-gate verdict stops the run.

1. Run the TDD-evidence check (G3 rules) on `$ATTEMPT_DIR`. It reads only the agent's command records, snapshots, and commits; it never reads the hidden reference. It writes `tdd-check.json` with the slice and attempt IDs, `start_sha`, `candidate_sha`, every test's classification (behavior development, characterization, post-implementation), its RED classification and record, short excerpts of its RED and GREEN output (failing line, assertion lines, pytest summary; D36), the GREEN and regression status, a check that every `output.log` matches its recorded hash, and a verdict on the RED gate. Every record also carries its start and finish time, and a `timeline` block names the last RED run, the first record that saw changed implementation files, and the first GREEN run, so reviewers can check the order themselves (D48). Keep a copy in `$ATTEMPT_DIR/`. A failed RED-gate verdict stops the run before the push.
2. In the workspace, on the slice branch at the frozen candidate, create `review-input/<slice>/<attempt>/` containing `specification.md` (the approved public specification), `tdd-check.json`, and `mutation.json` (`{"target": "app01/<module>.py", "tests": "app01/tests/agent/<slice>/"}`, naming the module the attempt changed, D34). Commit only that folder as the operator, for example `evidence(slice-01): attempt-01 TDD-evidence result`. Record the commit SHA as `tdd_result_commit`.
3. Push the branch with the student's credentials. On the first attempt, open the PR against `main` with `gh pr create`, linking the slice Issue; later attempts update the same PR by pushing. Record the push output and `pull_request_url` in the attempt folder.
4. Post the attempt-summary comment on the PR as soon as it opens (D45): attempt ID, candidate and TDD-result SHAs, the RED-gate verdict, hidden-reference example and property counts on the candidate and the original code, and diff coverage. Until the slice's reference is released it holds counts only: no reference row descriptions, gap details, or counterexamples. It is always a comment, never the PR description, which the reviewers' `Read` tool can reach through the CI event file, and never a committed file. After CI, check each review transcript (tools `Read` only; every read path inside the packet) and update the same comment with the CI test, coverage, and mutation results, the review verdicts, and the requirement mapping (G2), which the operator completes while CI runs. After the human decision (I2), add the decision. Keep each posted version of the comment in the attempt folder.

Tools:

```bash
python3 operator/tdd-check.py "$ATTEMPT_DIR" --start <start SHA> --candidate <candidate SHA> \
  --slice slice-01 --attempt attempt-01          # step 1; exits 1 when the RED gate fails
operator/evaluate-attempt.sh "$ATTEMPT_DIR" app01/tests/agent/slice_01 \
  operator/references/slice-01/<example file> [--properties <property file>]   # G1, G1b (D45: before the push)
python3 operator/publish-attempt.py slice-01 attempt-01 "$ATTEMPT_DIR" \
  operator/specifications/slice-01.md --issue <N>  # steps 2 and 3
python3 operator/post-attempt-summary.py "$ATTEMPT_DIR" --stage open   # step 4
```

`operator/run-pipeline.py` runs F5 and all of F6 in this order with one command, from the freeze to the updated summary comment, and resumes after an interruption by skipping each step whose output exists (D45):

```bash
python3 operator/run-pipeline.py "$ATTEMPT_DIR" --evidence-id slice-01/attempt-01 \
  --slice slice-01 --attempt attempt-01 --start <start SHA> \
  --spec operator/specifications/slice-01.md --reference operator/references/slice-01/<example file> \
  [--properties <property file>] --agent-tests app01/tests/agent/slice_01 --issue <N>
python3 operator/run-pipeline.py "$ATTEMPT_DIR" --update-summary ci     # after G2 and the mutation triage
python3 operator/run-pipeline.py "$ATTEMPT_DIR" --update-summary decision --decision "<text>"   # after I2
```

After CI it downloads the `tests`, `mutation`, and review artifacts, checks that each review comment equals its file, and runs `operator/check-review-isolation.py`, which writes `review-isolation.json`. `publish-attempt.py` refuses to push an attempt whose manifest says `"workflow": "formal-d45"` until `evaluation/reference-summary.json` exists; it never reads the hidden result. Verified on 2026-11-26 with a scratch rehearsal (`--no-push`; a hidden reference that fails on purpose still reached the TDD-result commit) and on pilot-05's PR #7 (summary posted and edited in place; isolation check passed for both reviewers).

`tdd-check.py` reads only `agent-records/` and the two commits. Validated on the pilots: pilot-02 and pilot-03 pass, and pilot-01 fails because six of its RED runs saw changed implementation files, which matches its recorded history. A rehearsal with implementation before RED also fails. `publish-attempt.py` refuses to run unless the verdict is `pass`, the branch is `slice-*`, and `HEAD` is the checked candidate. It derives the mutation target from the changed implementation module (`--target` when several changed), and its commit may touch only `review-input/<slice>/<attempt>/`.

## 10. Procedure G: evaluate tests and implementation

**Inputs:** frozen candidate and human reference. **Execution context:** CI for the regression and coverage runs (Procedure K); an evaluator-controlled local clone for everything that uses the hidden reference. **Timing:** G1 and G1b run after the TDD-evidence check and before the push (F6, D45); G2 may finish while CI runs.

### G1. Run regressions and structural coverage

CI runs the following commands on every PR update and every push to `main` (D31). Download each run's artifacts into `$ATTEMPT_DIR/ci/`. Run the commands locally only to reproduce or investigate a CI result, from `backend/`, using a fresh evidence directory for each invocation:

```bash
python manage.py check --settings=Test.settings_test
python -m coverage run --branch --source=app01 -m pytest -q
python -m coverage json -o "$ATTEMPT_DIR/coverage.json"
python -m coverage report --show-missing \
  > "$ATTEMPT_DIR/coverage-summary.txt"
```

Wrap the test/coverage commands with the recorder. Generate reports even after a failing test command, but label them as coverage from an incomplete/failing run. Preserve the test command's exit status independently of report generation. Keep each run's `.coverage` data in its evidence directory using `COVERAGE_FILE` if running several suites.

Read JSON counts for the fixed module scope and compute separate metrics:

$StatementCoverage = CoveredStatements / TotalStatements$

$BranchCoverage = CoveredBranches / TotalBranches$

Report counts and percentages. Use `N/A` for a scope with no branches. With branch measurement enabled, a displayed aggregate percentage can combine statement and branch opportunities; use the separate counts for the two reported metrics. See [Coverage.py branch measurement](https://coverage.readthedocs.io/en/latest/branch.html) and [JSON reporting](https://coverage.readthedocs.io/en/latest/commands/cmd_json.html).

Keep suites distinguishable: characterization tests, agent first-pass tests, human reference tests, and later revised tests. For agent-only coverage of S1, select `app01/tests/agent/slice_01/` instead of the complete suite. Set `COVERAGE_FILE` to a distinct file per suite before running coverage and its report commands:

```bash
export COVERAGE_FILE="$(mktemp -d)/agent-only.coverage"   # temporary data file; keep only the JSON and text reports
python -m coverage run --branch --source=app01 -m pytest -q app01/tests/agent/slice_01/
python -m coverage json -o "$ATTEMPT_DIR/agent-only-coverage.json"
```

An evaluator can place hidden executable tests under `reference_tests/` in an isolated evaluation checkout and run `python -m pytest -q reference_tests/`. A combined run explicitly selects both `app01/tests/` and `reference_tests/`. Record the selected test IDs with `pytest --collect-only -q` for every measured suite. Keep reference files and outputs outside implementation access until human-authorized feedback. Run these evaluations with `operator/evaluate-attempt.sh`: it records every run that executes the hidden reference in the git-ignored `operator/references/evaluations/<slice>-<attempt>/` and writes only `reference-summary.json` (exit codes and pass/fail counts) to `$ATTEMPT_DIR/evaluation/`, so reference source never enters `artifacts/`. Release a reference only after every attempt that uses it has finished, following the release rule in the repository `CLAUDE.md`.

### G1a. Report structural coverage without a threshold

Coverage is supporting evidence (D10); no threshold applies, and CI never fails on coverage. For every frozen candidate, report statement and branch counts for the fixed scope `app01/models.py`, `app01/serializers.py`, `app01/views.py`, and `app01/permissions.py`, separately for the full suite (CI artifact `coverage.json`) and the agent-only suite (local, G1). Compute the two metrics from the JSON counts as above, and give counts with every percentage.

### G1b. Report diff coverage of the attempt's changes

Diff coverage measures whether the agent's own tests execute the production code the attempt changed (D41). `operator/evaluate-attempt.sh` runs `operator/diff-coverage.py` after the agent-only coverage run; it reads `candidate-tracked.diff` (start commit to frozen candidate) and `evaluation/agent-only-coverage.json`, and writes `evaluation/diff-coverage.json`. To recompute it for a finished attempt:

```bash
python3 operator/diff-coverage.py "$ATTEMPT_DIR"
```

Changed lines are the added lines of the diff; test files are excluded, and changed production files outside the coverage scope are listed as unmeasured. A branch counts when its source line is a changed line. Report both metrics with counts:

$DiffStatementCoverage = CoveredChangedStatements / ChangedStatements$

$DiffBranchCoverage = CoveredChangedBranches / ChangedBranches$

Under the RED gate (D16) the expected result is 100%; no threshold applies (D10). Triage every uncovered changed line or branch in `human-review.md` as one of:

| Category | Meaning |
| --- | --- |
| Untested code | Code no test drove; a TDD-discipline finding against D16 |
| Unreachable or defensive code | A guard that valid inputs through the API cannot reach; give the reason |
| Refactor-only change | Moved or renamed code with unchanged behavior; confirm with the regression suite |

Coverage.py does not measure conditional expressions (`a if c else b`) or short-circuit operands as branches, so an expression on a single changed line can hide an untested path; note such lines during triage. Validation on recorded pilots (D41): pilot-02 statements 4/4 and branches 2/2; pilot-03 10/11 and 5/6; pilot-04 10/11 and 5/6. In pilot-03 and pilot-04 the uncovered line is the same kind of guard, the early return for a request without a session user (`if user_id is None:` in pilot-03, `if not user_id:` in pilot-04).

### G2. Map tests to the independent reference

Create a row for each frozen reference requirement:

```text
reference_id | partition/boundary/rule_id | agent_test_id |
input_exercised | assertion_checked | oracle_validated |
covered/missing/incorrect/uncertain | evidence | evaluator
```

A test name or execution path alone does not establish coverage. Inspect its inputs, assertions, and persisted state checks. Mark incorrect or uncertain oracles separately. Count only rows with verified behavior and correct assertions as covered.

$TestRequirementCoverage = CoveredReferenceRequirements / ApplicableReferenceRequirements$

$DecisionRuleCoverage = CoveredValidRules / ApplicableValidRules$

Keep mandatory and optional requirement counts separate. Record partition and boundary counts similarly. Run executable hidden tests in the evaluator environment to validate implementation correctness, then label that result separately from mapping the agent's own tests. When the reference contains properties (D41), report example tests and properties separately, for example "12/12 examples, 3/3 properties," and keep each shrunk counterexample with the private reference-run records.

### G3. Validate TDD-process evidence

For each cycle, check test-before-implementation snapshots, a meaningful RED output, a corresponding implementation change, GREEN output, and regression status. Count invalid/unverified/already-green behavior cycles explicitly. F6 applies these rules before the push and commits the result as `tdd-check.json`, which the CI reviewers read.

$RedObservationRate = ValidBehavioralREDCycles / RecordedBehaviorDevelopmentCycles$

Report characterization cycles separately and disclose suspected missing cycles. If recording completeness cannot be established, qualify the rate as covering recorded cycles only. A high rate does not independently prove the correctness of test oracles.

### G4. Apply acceptance decisions

Use the mandatory reference requirements. A human reviews failed regressions, incorrect behavior, missing requirements, surviving mutants, uncovered changed lines and branches (G1b), and process gaps before accepting a slice. Preserve initial evidence even if later revisions resolve every gap.

**Exit condition:** evaluation tables contain counts, scope, exclusions, and artifact links; every open issue has a recorded disposition.

## 11. Procedure H: run mutation testing

**Inputs:** a frozen candidate, exact test-suite selection, and a passing unmutated test run. **Target:** every formal slice, on the module it changes (D34).

CI runs mutation testing on every PR update and every push to `main` (D31), reading the target module and agent test directory from `review-input/<slice>/<attempt>/mutation.json`. Its results are reported and never fail the run. `operator/mutation-attempt.sh` implements the same run locally; it served the pilots and reproduces a CI result when needed. The CI summary splits mutants into the functions the attempt changed and the rest of the module (`mutation-split.json`, D37). Download the CI mutation artifact for each frozen candidate into `$ATTEMPT_DIR/evaluation/07-mutation/` and triage the survivors of the changed functions there; the slice's score uses those mutants, and mutants of other functions are reported as outside the attempt's scope. Time limits: 30 minutes for a smoke run, two hours for a full run (D28).

Use a disposable evaluation clone containing the candidate and frozen agent tests. Keep it separate from the accepted implementation checkout. Use the same locked dependency environment. The proposed tool is mutmut 3.x; confirm the installed version and options with `mutmut --help` before the pilot.

Create `backend/pyproject.toml` with this starting configuration, or merge the section into an existing file:

```toml
[tool.mutmut]
source_paths = ["app01/"]
only_mutate = ["app01/serializers.py"]
do_not_mutate = ["app01/tests/*", "app01/migrations/*"]
also_copy = ["Test/", "pytest.ini", "conftest.py", "manage.py"]
pytest_add_cli_args_test_selection = ["app01/tests/agent/"]
```

Copy `manage.py`: pytest-django locates the Django project through it, and without a copy inside `mutants/` it imports the unmutated source, so mutmut reports that no test covers any mutant (observed on November 21; `operator/mutation-attempt.sh` implements this procedure). The example targets serializer functions. Change the path to the actual high-risk module selected before running. Explicitly select agent-generated tests for the formal effectiveness measurement; omit human reference tests from that run. Run a separately labeled combined-suite analysis if useful.

The [mutmut documentation](https://mutmut.readthedocs.io/en/latest/) describes the configuration keys, function-oriented mutation scope, and POSIX/WSL requirement. The installed version is frozen during the pilot; verify its configuration against its matching documentation.

Steps:

1. Run `python -m pytest -q` in the disposable clone and capture its pass status.
2. Record the target functions, configuration, test IDs, source hash, tool version, and time budget.
3. Run `mutmut run` for a bounded smoke check. Inspect import paths and source mapping to ensure the tool executes mutated code.
4. Save the tool's working/results directory and console output. Inspect survivors with `mutmut browse`; use the installed tool's supported show/result commands where available, recording their help and output.
5. If a mutant must be applied for inspection, apply it only in the disposable clone. Preserve the diff and the failing/surviving test output.
6. Classify killed, survived, uncovered, invalid, timed-out, and not-executed mutants. Record equivalence judgments with a behavior-based reason.
7. Verify the original candidate still passes outside the mutation workspace.

For a completed, fully classified applicable set:

$MutationScore = KilledMutants / ClassifiedNonEquivalentMutants$

Count applicable surviving/uncovered faults in the denominator. Report timeout, invalid, equivalent, uncertain, and unexecuted counts separately. If the run stops early, label the score provisional and give the evaluated/generated counts. Do not present an incomplete subset as the complete module score.

Mutmut may restrict mutation generation to called functions; report that limitation and the declared target scope. A zero-mutant result does not establish test effectiveness. If Django integration fails, preserve the failure and narrow to a real extracted policy function with tests, then disclose the reduced scope. Keep manual seeded-fault checks separately labeled if used as a fallback.

**Exit condition:** at least one meaningful bounded mutation analysis has preserved outputs and human-triaged survivors, or a precise unresolved integration limitation is reported.

## 12. Procedure I: independent LLM review and human decision

**Inputs:** the pushed attempt (frozen candidate plus TDD-result commit), the CI test, coverage, and mutation results, and the hidden-reference evaluation from G for the human decision only. The hidden-reference counts also appear in the attempt-summary comment on the PR (F6 step 4, D45); the reviewers cannot read it.

### I1. LLM review in CI

The review runs only in CI (D32), in the review job of Procedure K, on every PR update. For each of the two adapted ECC agents, `code-reviewer` and `pr-test-analyzer`, the job:

1. builds a packet from the PR head: `candidate.diff` (start commit to frozen candidate), the candidate backend source, `review-input/<slice>/<attempt>/` (specification, `tdd-check.json` with RED and GREEN excerpts, `mutation.json`), the CI test, coverage, and mutation results, and `MANIFEST.md` with every file's hash;
2. starts a fresh Claude Code session in a clean directory holding only the packet and the review agent's `.claude/`, with the agent as session agent, tool list `Read`, and model and effort per D06;
3. posts the reviewer's final answer as one PR comment headed with the reviewer, attempt ID, frozen candidate SHA, and TDD-result commit SHA;
4. uploads the full transcript and the answer as workflow artifacts.

The packet never contains a file derived from the hidden reference (D29), and each reviewer receives only the run's `tests` and `mutation` artifacts, never the other reviewer's output. Reviewer independence means a separate context and role in a fresh session; the model may be the same as the implementation agent's (D06).

Reviewer prompt (`operator/prompts/review.txt`, copied into `NoteGenius-refactored` as `.github/review/review-prompt.txt`):

```text
Review this frozen NoteGenius candidate in ./packet against the
specification it contains. Apply your agent checklist. Start with
packet/MANIFEST.md, which lists every file in the packet.
Do not edit code, tests, specifications, or evidence. Do not launch another
agent, post comments, approve a PR, merge, or trigger implementation.

Check specification compliance; test inputs and oracles; weak assertions;
over-mocking; boundaries; authorization; regression risks; surviving mutants;
and completeness of RED/GREEN evidence. Distinguish confirmed findings from
questions and missing evidence. Cite file locations and artifact records.

Return a table: finding ID, severity/category, claim, evidence, suggested
follow-up, and confidence. Finish with limitations. Findings are advisory.
```

The workflow, not the reviewer, posts the comment. Download each reviewer's transcript and answer into the attempt folder as `review-<reviewer>.jsonl` and `review-<reviewer>.md`, and confirm in each transcript's `init` event that the intended agent is loaded.

Pilots used the local form of this procedure: `operator/build-review-packet.sh` built the packet in a separate review workspace, and both reviewers ran there with `operator/claude-agent-settings.json`. Those packets included the requirement mapping and reference summary; D29 removes both for formal slices.

### I2. Human review and decision

The human reviews the PR with the CI results, both review comments, the attempt-summary comment, and the local hidden-reference evaluation from G, and comments on the PR. The human sees the hidden result before reading the reviews, so record Human Additional Findings as made with it visible (D45). Record `accepted`, `partially accepted`, or `rejected` for each finding, with reasons and links to tests or source evidence. Before the decision, copy every review comment and human comment into the attempt's `human-review.md`, so the evidence does not depend on GitHub. A pilot ends when both reviews are saved (D23); formal slices always require dispositions and a decision.

Classify needed changes as implementation feedback or specification revision. A revision receives a new specification/reference version. An authorized follow-up receives `attempt-02` on the same branch and PR, preserving `attempt-01` (D34). Record what feedback became visible to the implementation agent. Evaluate revised results separately.

**Exit condition:** the human records acceptance and merges the PR into `main`, records a bounded revision authorization, or records a documented stop decision.

## 13. Procedure J: set up NoteGenius-refactored and GitHub evidence

**Timing:** before S1. **Inputs:** D07, D30, D32, and D35.

1. **Create `NoteGenius-refactored`.** GitHub does not allow forking a repository into the account that owns it, and the upstream belongs to `liu-chun-wu`, so create an empty private repository `liu-chun-wu/NoteGenius-refactored` (no README, license, or `.gitignore`) and push the upstream history to it. Pushing history, rather than copying files, keeps the pinned commit `d2161820…` (D08) and its SHA. Share the repository with the TAs (D35). Record its URL and the upstream revision in `artifacts/baseline/source-record.md`.
2. **Point the workspace at `NoteGenius-refactored`.** In `$NOTEGENIUS_DIR`, rename the current remote to `upstream`, add `NoteGenius-refactored` as `origin`, and push the pinned commit as its `main`: `git push origin d2161820e2a94536170f6bf95bb8c09848b93192:refs/heads/main`. The pilot branch `ngtdd-baseline` and its uncommitted pilot-03 changes stay local; clear them before S1 (F1 step 1). The agent never uses either remote.
3. **Setup commit on `main` of `NoteGenius-refactored`.** Commit the test infrastructure from Procedure B, `tools/`, the implementation `.claude/` (C1), and the CI workflow and review files from Procedure K. This commit precedes every formal slice.
4. **Guard `main`.** Changes reach `main` only through a merged PR with passing tests, and only the student merges (D30). GitHub offers no branch protection for private repositories on a free personal account, so follow this rule by procedure; enable a branch protection rule if the account gains GitHub Pro (free through the GitHub Student Developer Pack). Private repositories also have a monthly limit of free Actions minutes; check usage after the first slice.
5. **Add the review credential.** Run `claude setup-token` and store the token as the repository secret `CLAUDE_CODE_OAUTH_TOKEN` (D32). Never commit it.
6. **Per slice.** Create the slice Issue before the run: goal, risk, specification link/version, scope, acceptance criteria, artifact expectations, owner. F6 opens the PR; its description states the resulting behavior, linked Issue, implementation scope, and the evidence locations, and later comments add the human decision status.

Remote writes follow D30 (push and PR by the operator pipeline with the student's credentials) and D32 (review comments by the CI workflow). Verify returned URLs and remote head SHAs against `run-manifest.json`. Human merge authority remains unchanged.

**Exit condition:** every formal slice links an Issue, PR, frozen candidate SHA, TDD-result commit, CI runs, review comments, human record, and final disposition.

## 14. Procedure K: configure CI in NoteGenius-refactored

**Inputs:** `NoteGenius-refactored` (Procedure J), accepted test infrastructure, locked dependencies, and at least one collected test.

The workflow lives at `.github/workflows/slice-ci.yml` in `NoteGenius-refactored`, committed in the setup PR (Procedure J); the copy below matches it. It implements D31: a pull request opened or updated runs tests with coverage, mutation testing, and both LLM reviews; a push to `main` runs tests with coverage and mutation testing. No other event triggers it. Every job checks out the PR head commit, so CI evaluates exactly the pushed attempt; GitHub's default for pull requests is a temporary merge commit. Mutation testing and the reviews run for `slice-*` branches only, so setup or maintenance PRs run the tests job alone; a push to `main` that merges no slice skips mutation testing.

```yaml
# Slice CI (final-project decisions D31, D32, D33; guide Procedure K).
# Pull request opened or updated: tests with coverage, mutation testing, both LLM reviews.
# Push to main (merged PR): tests with coverage, mutation testing.
# Mutation and review run for slice branches (slice-*); coverage and mutation never fail the run (D10, D31).
# The mutation summary splits mutants into the functions the attempt changed and the rest of the module (D37).
name: Slice CI
on:
  pull_request:
    types: [opened, synchronize]
  push:
    branches: [main]
permissions:
  contents: read
env:
  BACKEND_DIR: backend
jobs:
  tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.head.sha || github.sha }}
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: '3.11'
      - name: Install locked dependencies
        run: python -m pip install -r requirements-test.lock.txt
      - name: Check dependencies
        run: python -m pip check
      - name: Django checks
        working-directory: ${{ env.BACKEND_DIR }}
        run: python manage.py check --settings=Test.settings_test
      - name: Test with coverage
        working-directory: ${{ env.BACKEND_DIR }}
        run: python -m coverage run --branch --source=app01 -m pytest -q --junitxml=junit.xml
      - name: Export coverage
        if: always()
        working-directory: ${{ env.BACKEND_DIR }}
        run: |
          python -m coverage json -o coverage.json
          python -m coverage report --show-missing > coverage-summary.txt
          python -m coverage report --show-missing --include='app01/models.py,app01/serializers.py,app01/views.py,app01/permissions.py' > coverage-scope.txt
      - name: Upload test evidence
        if: always()
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: tests
          path: |
            ${{ env.BACKEND_DIR }}/junit.xml
            ${{ env.BACKEND_DIR }}/coverage.json
            ${{ env.BACKEND_DIR }}/coverage-summary.txt
            ${{ env.BACKEND_DIR }}/coverage-scope.txt
          if-no-files-found: warn

  mutation:
    if: github.event_name == 'push' || startsWith(github.head_ref, 'slice-')
    runs-on: ubuntu-latest
    continue-on-error: true
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.head.sha || github.sha }}
          fetch-depth: 0
      - name: Locate the attempt's mutation target
        run: |
          set -euo pipefail
          if [ "${{ github.event_name }}" = pull_request ]; then
            CFG=$(git diff --name-only HEAD~1 HEAD | grep -E '^review-input/[^/]+/attempt-[0-9]+/mutation.json$' | sort | tail -1 || true)
            test -n "$CFG" || { echo "::error::PR head is not a TDD-result commit with mutation.json (guide F6)"; exit 1; }
          else
            CFG=$(git diff --name-only "${{ github.event.before }}" HEAD 2>/dev/null | grep -E '^review-input/[^/]+/attempt-[0-9]+/mutation.json$' | sort | tail -1 || true)
            if [ -z "$CFG" ]; then echo "::notice::No slice merged in this push; mutation testing skipped"; echo "SKIP=1" >> "$GITHUB_ENV"; exit 0; fi
          fi
          echo "CFG=$CFG" >> "$GITHUB_ENV"
          echo "TARGET=$(jq -r .target "$CFG")" >> "$GITHUB_ENV"
          echo "AGENT_TESTS=$(jq -r .tests "$CFG")" >> "$GITHUB_ENV"
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        if: env.SKIP != '1'
        with:
          python-version: '3.11'
      - name: Install locked dependencies
        if: env.SKIP != '1'
        run: python -m pip install -r requirements-test.lock.txt
      - name: Run mutmut
        if: env.SKIP != '1'
        working-directory: ${{ env.BACKEND_DIR }}
        run: |
          cat > pyproject.toml <<EOF
          [tool.mutmut]
          source_paths = ["app01/"]
          only_mutate = ["$TARGET"]
          do_not_mutate = ["app01/tests/*", "app01/migrations/*"]
          also_copy = ["Test/", "pytest.ini", "conftest.py", "manage.py"]
          pytest_add_cli_args_test_selection = ["$AGENT_TESTS"]
          use_git_change_detection = false
          EOF
          mkdir -p mutation-out
          cp pyproject.toml mutation-out/
          {
            echo "config $CFG; target $TARGET; tests $AGENT_TESTS"
            echo "mutmut $(mutmut --version | awk '{print $NF}')"
            echo "target sha256 $(sha256sum "$TARGET" | cut -d' ' -f1)"
            echo "== unmutated run"; python -m pytest "$AGENT_TESTS" -q -p no:cacheprovider | tail -1
          } > mutation-out/summary.txt
          start=$(date +%s)
          timeout 120m mutmut run > mutation-out/run-console.log 2>&1 || echo "mutmut run exit $?" >> mutation-out/summary.txt
          echo "elapsed_seconds $(( $(date +%s) - start ))" >> mutation-out/summary.txt
          mutmut results --all true > mutation-out/results.txt 2>&1 || true
          mkdir -p mutation-out/survivors
          grep -E ": (survived|no tests)" mutation-out/results.txt | sed 's/:.*//' | while read -r m; do
            mutmut show "$m" > "mutation-out/survivors/$m.diff" 2>&1 || true
          done
          echo "== status counts" >> mutation-out/summary.txt
          sed -nE 's/.*:[[:space:]]*([a-z][a-z ]*[a-z])[[:space:]]*$/\1/p' mutation-out/results.txt | sort | uniq -c >> mutation-out/summary.txt
          # Split by scope: functions the attempt changed versus the rest of the module.
          INPUT="$GITHUB_WORKSPACE/$(dirname "$CFG")"
          START=$(jq -r .start_sha "$INPUT/tdd-check.json")
          CAND=$(jq -r .candidate_sha "$INPUT/tdd-check.json")
          git -C "$GITHUB_WORKSPACE" show "$START:backend/$TARGET" > mutation-out/target-at-start.py 2>/dev/null || : > mutation-out/target-at-start.py
          git -C "$GITHUB_WORKSPACE" show "$CAND:backend/$TARGET" > mutation-out/target-at-candidate.py
          python "$GITHUB_WORKSPACE/.github/scripts/mutation-split.py" mutation-out/results.txt "$TARGET" \
            mutation-out/target-at-start.py mutation-out/target-at-candidate.py \
            -o mutation-out/mutation-split.json >> mutation-out/summary.txt
          cat mutation-out/summary.txt
      - name: Upload mutation evidence
        if: always() && env.SKIP != '1'
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: mutation
          path: ${{ env.BACKEND_DIR }}/mutation-out/

  review:
    if: always() && github.event_name == 'pull_request' && startsWith(github.head_ref, 'slice-')
    needs: [tests, mutation]
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: write
    strategy:
      fail-fast: false
      matrix:
        reviewer: [code-reviewer, pr-test-analyzer]
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.head.sha }}
          fetch-depth: 0
      # Reviewers receive only this run's test and mutation results, never another review (D29, D32).
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          name: tests
          path: ci-results/tests
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        continue-on-error: true
        with:
          name: mutation
          path: ci-results/mutation
      - name: Install Claude Code (version recorded in D05)
        run: npm install -g @anthropic-ai/claude-code@2.1.326
      - name: Build the review packet
        run: |
          set -euo pipefail
          TDD=$(git diff-tree --no-commit-id --name-only -r HEAD | grep -E '^review-input/[^/]+/attempt-[0-9]+/tdd-check.json$' || true)
          test -n "$TDD" || { echo "::error::PR head is not a TDD-result commit (guide F6)"; exit 1; }
          INPUT=$(dirname "$TDD")
          START=$(jq -r .start_sha "$TDD")
          CAND=$(jq -r .candidate_sha "$TDD")
          ATTEMPT=$(jq -r .attempt_id "$TDD")
          REVIEW="$RUNNER_TEMP/review"
          mkdir -p "$REVIEW/packet/candidate"
          cp -r .github/review/.claude "$REVIEW/.claude"
          git diff "$START" "$CAND" > "$REVIEW/packet/candidate.diff"
          git archive "$CAND" backend | tar -x -C "$REVIEW/packet/candidate"
          cp -r "$INPUT" "$REVIEW/packet/review-input"
          cp -r ci-results "$REVIEW/packet/ci-results"
          (cd "$REVIEW/packet" && find . -type f | sort | xargs sha256sum > "$RUNNER_TEMP/manifest.txt" && mv "$RUNNER_TEMP/manifest.txt" MANIFEST.md)
          { echo "REVIEW=$REVIEW"; echo "CAND=$CAND"; echo "ATTEMPT=$ATTEMPT"; echo "TDD_RESULT=$(git rev-parse HEAD)"; } >> "$GITHUB_ENV"
      - name: Run the reviewer
        working-directory: ${{ env.REVIEW }}
        env:
          CLAUDE_CODE_OAUTH_TOKEN: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
        run: |
          set -o pipefail
          claude -p "$(cat "$GITHUB_WORKSPACE/.github/review/review-prompt.txt")" \
            --agent "${{ matrix.reviewer }}" --tools "Read" \
            --model claude-opus-5-5 --effort high \
            --setting-sources project --strict-mcp-config \
            --permission-prompts none \
            --output-format stream-json --verbose < /dev/null > review.jsonl
          jq -r 'select(.type=="result") | .result' review.jsonl > review.md
          test -s review.md
      - name: Post the review comment
        working-directory: ${{ env.REVIEW }}
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          {
            echo "**${{ matrix.reviewer }}** · ${ATTEMPT} · candidate \`${CAND}\` · TDD result \`${TDD_RESULT}\`"
            echo
            cat review.md
          } > comment.md
          gh pr comment "${{ github.event.pull_request.number }}" --repo "${{ github.repository }}" --body-file comment.md
      - name: Upload the review transcript
        if: always()
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: review-${{ matrix.reviewer }}
          path: |
            ${{ env.REVIEW }}/review.jsonl
            ${{ env.REVIEW }}/review.md
          if-no-files-found: warn
```

Files the template expects in `NoteGenius-refactored`, all committed in the setup commit (Procedure J):

| Path | Content |
| --- | --- |
| `.github/review/.claude/agents/` | `code-reviewer.md` and `pr-test-analyzer.md` from `ecc-adapted/review/.claude/agents/` |
| `.github/review/.claude/settings.json` | `ecc-adapted/review/.claude/settings.json` |
| `.github/review/review-prompt.txt` | `operator/prompts/review.txt` |
| `.github/scripts/mutation-split.py` | Splits mutmut results into the attempt's changed functions and the rest of the module (D37) |

Action revisions are pinned to official release tags: checkout v7.0.1, setup-python v7.1.0, upload-artifact v7.0.2, download-artifact v8.0.2 (resolved 2026-11-22). The review job installs Claude Code 2.1.326, the version recorded in D05. Verify the workflow on a throwaway `slice-00-*` PR before S1, including the review job with `CLAUDE_CODE_OAUTH_TOKEN`. Verified on 2026-11-22 with throwaway PR #2 in `NoteGenius-refactored` (closed unmerged): a one-test-file rehearsal attempt passed through `freeze-attempt.py --start`, `tdd-check.py`, and `publish-attempt.py`, and run 45038473444 passed tests, mutation testing (4 killed, 3 without tests in an untouched function), and both reviews, which posted labeled comments and read only the `tests` and `mutation` artifacts. Two earlier rehearsal runs found and fixed two problems: a test that never calls the mutated function leaves mutmut nothing to check, and downloading every artifact exposed earlier review transcripts to the reviewers. GitHub deletes workflow artifacts after a retention period, so download each attempt's artifacts promptly (G1, H, I1).

The hidden reference never enters `NoteGenius-refactored` or CI (D11, D29). Lint and type checks are added only after their scope is defined and baseline findings are resolved or documented; do not label unexecuted checks as passing. CI results and review comments never authorize another development attempt.

**Exit condition:** a real workflow run on the exact PR head has inspectable test, coverage, mutation, and review results; local and CI results remain distinguishable.

## 15. Procedure L: compare baseline and final results

**Timing:** December 16–18. **Inputs:** original source, frozen candidates, accepted final source, and evaluation protocol.

1. Recreate the locked test environment in a fresh checkout.
2. Run the documented final checks and preserve output and environment details.
3. For reproducible before/after behavior comparisons, run the same relevant reference cases against original and final implementations in evaluator-controlled environments.
4. Keep original native-suite results, characterization-suite results, agent-suite results, and common-reference results in separate columns.
5. Compare fixed-scope statement/branch counts, covered reference requirements, decision rules, valid RED cycles, defects verified/fixed, mutation scope/results, review findings, and human effort.
6. Explain behavior changes and why the human specification accepts them. Document unresolved failures, exposed references, unavailable metrics, and scope changes.
7. Check every reported number against its artifact and denominator.

Baseline coverage from an empty upstream suite and final coverage from a larger suite describe the observed change; they do not isolate ECC's causal effect. This project has no controlled alternative-workflow experiment. Treat repeated-run reliability and additional comparison arms as optional work after core deliverables.

## 16. Procedure M: prepare progress and final deliverables

### ECC progress demonstration

By November 22, two days before the progress report on November 24 (D19):

1. Populate the ECC component analysis with exact source paths, adaptations, invocation evidence, and status: inspected/configured/executed/unverified.
2. Select the clearest pilot or first-pass cycle; state which class it belongs to.
3. Prepare excerpts showing specification, test snapshot, RED, minimal implementation, GREEN, and regression results.
4. Prepare one requirement-mapping example and one concrete integration limitation.
5. Record the original interaction. Rehearse a short deterministic local test command for class.
6. Prepare slides, logs, and a recording backup following the [progress-report plan](progress-report/ecc-progress-report-plan.md). The workflow dashboard (`operator/dashboard/server.py`, then `http://127.0.0.1:8765/`) shows every attempt's stage and agent status and replays a frozen attempt such as pilot-02 or pilot-03 without an AI service (D24). For the progress report, run it with `--offline`: the pilot layout shows the hidden answer check, requirement check, coverage, and mutation panels; formal attempts add the GitHub PR and CI panel (D38). Attempts with `"workflow": "formal-d45"` show the D45 stage order (Hidden answers before Push & PR), the attempt-summary comment in the GitHub panel and the activity list, and the isolation result on each reviewer card.
7. Record instructor feedback and update future work without rewriting historical evidence.

### Final report and package

By December 21, produce a report with objectives, methods, results, findings, limitations, and reflection. Include an explicit **Test Strategy Document** section containing risk assessment, equivalence partitions, boundary values, decision rules where applicable, test-case design, levels, oracles, substitutions, regression scope, coverage criteria, and exit conditions.

Link all deliverables through `doc/evidence-index.md`: setup instructions, source/ECC revisions, public specifications, released references, tests, CI runs, TDD logs, coverage/mutation reports, Issues/PRs, LLM findings, human decisions, and presentation assets. Release private references only after all relevant implementation attempts are finished.

On December 22, perform the readiness checklist in the execution plan, freeze a submission package with checksums, and record its revision. Submit when the channel is available and submission is authorized. Preserve a receipt if submitted; otherwise mark the package submission-ready and record the remaining logistics. Keep December 23–29 for essential corrections and submission handling.

## 17. Troubleshooting and stop conditions

| Symptom | Check and next action |
| --- | --- |
| Clone/install cannot resolve a host | Verify network in the execution environment; use a source archive or connected service read when appropriate; preserve provenance |
| Linux install fails on Windows packages | Use the documented test subset; preserve the upstream requirements and record the adaptation |
| PyMySQL import failure under SQLite | Install the pinned PyMySQL dependency; `Test/__init__.py` imports it before settings load |
| Pytest finds no tests | Check working directory, `pytest.ini`, names, and collection output; record baseline zero separately |
| Django selects MySQL unexpectedly | Confirm `DJANGO_SETTINGS_MODULE` and command-line settings; core guide uses `Test.settings_test` |
| Seed migration fails | Preserve traceback; inspect deterministic generated data; resolve as infrastructure before behavioral evaluation |
| Supposed ownership test acts anonymously | Check the custom session key and application user fixture; use actual login if relevant |
| RED fails on another missing field | Supply valid unrelated fields; rerun the intended behavior and retain both observations |
| Test passes before implementation | Check oracle and actual current behavior; classify as characterization or already-green, then select a missing requirement |
| Agent changes tests after implementation | Preserve both versions and chronology; do not retroactively claim the final test had an observed RED |
| Negative test passes only because another validation rejects input | Assert the intended error/condition and state; separate independent invalid inputs |
| Reviewer requests more work | Record finding and human disposition; wait for a human-triggered next attempt |
| Provider guard catches a call | Add the explicit substitute at the actual boundary; confirm the test evaluates application behavior |
| Mutation run cannot import Django modules | Check backend root, copied settings/config, installed pytest-django, and actual mutated module import path |
| Hidden reference reaches implementation context | Freeze current evidence, mark exposure, and distinguish subsequent results |
| Time budget expires | Preserve partial outputs and unresolved work; human decides continuation or reduced scope |

## 18. Immediate execution checklist

The next authorized execution session can begin with these steps:

1. Complete D01–D04 where information is available; leave unanswered course logistics explicitly pending.
2. Clone/pin both sources and preserve original NoteGenius source.
3. Create the test environment and test-only infrastructure.
4. Record baseline collection and one characterization test.
5. Adapt and install the project-scoped ECC components; create the operator settings file and runtime record; pass the canary and context-inventory checks (C1–C3).
6. Run and preserve the ECC pilot; choose the model and effort level based on its results.
7. Set up NoteGenius-refactored and CI (D07; Procedures J and K) and verify them on a test PR.
8. Freeze protocol, formal slice specification/reference, and attempt authorization.
9. Execute S1, evaluate the frozen first pass, review, and record the human decision.
10. Continue S2/S3 sequentially while preserving the December 15 feature freeze and December 22 completion target.

## 19. Source references

### Local project sources

- [Course description](final-project-requirements/final-project-description.pdf), pages 1–3: categories, deliverables, Test Strategy Document, rubric, reporting timeline.
- [Project design](project-design.md): project governance and evaluation model.
- [Execution plan](project-execution-plan.md): dates and milestones.
- [Progress-report plan](progress-report/ecc-progress-report-plan.md): provisional ECC demonstration.

### NoteGenius sources at the inspected revision

- [Requirements](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/requirements.txt).
- [Settings](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/Test/settings.py) and [package initialization](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/Test/__init__.py).
- [Models](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/app01/models.py), [serializers](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/app01/serializers.py), and [views](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/app01/views.py).
- [Permissions](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/app01/permissions.py), [API routes](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/app01/urls.py), and [root routes](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/Test/urls.py).
- [Placeholder tests](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/app01/tests.py), [seed migration](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/app01/migrations/0002_insert_fake_data.py), [AI utilities](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/backend/app01/utils.py), and [environment example](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/.env.example).
- [Frontend package scripts](https://github.com/liu-chun-wu/NoteGenius/blob/d2161820e2a94536170f6bf95bb8c09848b93192/frontend/package.json).

### ECC sources at the inspected revision

- [TDD skill](https://github.com/affaan-m/ECC/blob/3f14a103a8694e51c1df9a806217a6d0b5f7a6f7/.agents/skills/tdd-workflow/SKILL.md).
- [Canonical verification skill](https://github.com/affaan-m/ECC/blob/3f14a103a8694e51c1df9a806217a6d0b5f7a6f7/skills/verification-loop/SKILL.md) and [runtime-specific copy](https://github.com/affaan-m/ECC/blob/3f14a103a8694e51c1df9a806217a6d0b5f7a6f7/.agents/skills/verification-loop/SKILL.md).
- [Code reviewer](https://github.com/affaan-m/ECC/blob/3f14a103a8694e51c1df9a806217a6d0b5f7a6f7/agents/code-reviewer.md), [PR test analyzer](https://github.com/affaan-m/ECC/blob/3f14a103a8694e51c1df9a806217a6d0b5f7a6f7/agents/pr-test-analyzer.md), and [TDD guide](https://github.com/affaan-m/ECC/blob/3f14a103a8694e51c1df9a806217a6d0b5f7a6f7/agents/tdd-guide.md).

### Tool references

- [Claude Code documentation](https://code.claude.com/docs/en/overview). Options in Procedure C were checked against the installed version 2.1.326; re-check `claude --help` after any upgrade and record the version used for each run.

- [Django test execution](https://docs.djangoproject.com/en/5.1/topics/testing/overview/), [DRF testing helpers](https://www.django-rest-framework.org/api-guide/testing/), and [pytest-django settings](https://pytest-django.readthedocs.io/en/latest/configuring_django.html).
- [Mutation tool configuration](https://mutmut.readthedocs.io/en/latest/), [Coverage.py branch measurement](https://coverage.readthedocs.io/en/latest/branch.html), and [coverage JSON](https://coverage.readthedocs.io/en/latest/commands/cmd_json.html).
- [GitHub workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [checkout release](https://github.com/actions/checkout/releases/tag/v7.0.1), [setup-python release](https://github.com/actions/setup-python/releases/tag/v7.1.0), and [upload-artifact release](https://github.com/actions/upload-artifact/releases/tag/v7.0.2).

Tool documentation can change. Freeze installed versions and verify the matching options during the setup pilot. This guide's source inspection and syntax checks do not substitute for executing that pilot.
