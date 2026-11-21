# Progress Demo Run Sheet

Provisional version for an 8-minute slot (about 7:25 of speech), aligned with the slide deck "ECC TDD Progress Report" (claude.ai Slides artifact `MaWCq964McpptnDfAgzrPV`) and `doc/progress-report/progress-report.md`. Adjust timings once the slot length is confirmed (decision D03).

## Before class

| Check | Command or action | Expected |
| --- | --- | --- |
| Evidence tabs open | `artifacts/pilot/pilot-02/agent-records/R1-01-red/output.log`, `artifacts/pilot/pilot-02/candidate-tracked.diff`, `artifacts/pilot/pilot-02/test-requirement-map.json` | Ready for questions |
| Placeholders filled | Cover slide: presenter name and report date | No bracketed text left |
| Backup | PDF export of the deck | Usable if the slides are unavailable |

The presentation has no live command run. Slide 7 shows the recorded pilot-02 cycle as shortened code; the full test and fix are in `artifacts/pilot/pilot-02/`.

## Timeline

| Time | Slide | Say | Show or do |
| --- | --- | --- | --- |
| 0:00–0:10 | 1 Cover | Topic in one sentence | Cover slide |
| 0:10–0:40 | 2 Our goal | Agents claim TDD, but reviewers only see green tests; the goal is evidence a human can verify | Three role cards |
| 0:40–1:15 | 3 Project workflow | The six-step loop per slice (specify, agentic TDD, verify, evaluate, review, decide) and the schedule to December 22 | Pipeline and timeline |
| 1:15–1:35 | 4 Where we are now | Same picture: we are in setup, investigating the three ECC steps | Highlighted steps 2, 3, 5 and the first phase |
| 1:35–2:20 | 5 What is ECC | An open-source component library for coding agents: skills (task instructions) and agents (specialist roles); commands, hooks, and rules unused | Three building-block cards |
| 2:20–2:55 | 6 ECC components | Four components adapted and installed per project, all executed in both pilots; tdd-guide excluded | Component table |
| 2:55–3:50 | 7 Does it work on our code? | One TDD cycle on the real bug: original code, test written first, RED (`assert 500 == 400`), five-line fix with GREEN (13 passed) | Four code panels |
| 3:50–5:20 | 8 Is it usable as shipped? | With ECC's own rule, 1 of 2 new-behavior requirements had a test fail first; with our RED gate, 2 of 2. The gate is the one adaptation that changed the result | Before/after numbers |
| 5:20–6:35 | 9 Can we trust it? | Hidden reference, mutation testing (40 of 41), requirement map, ECC reviewers; verdict: usable under three conditions | Four result cards and the verdict |
| 6:35–7:25 | 10 Next steps | Limits, the batched-or-incremental RED decision, schedule to December 22 | Schedule table |

## Likely questions

| Question | Answer | Evidence |
| --- | --- | --- |
| How do you know the tests came first? | The recorder saved source snapshots for every run; all 10 RED snapshots hold the original `serializers.py`, and the last RED started 35 seconds before the first changed snapshot | `artifacts/pilot/pilot-02/run-manifest.json`, `red_gate_check` |
| Could the agent read the hidden reference? | No: read-deny rules and the Bash sandbox block the operator folder; a canary file was unreadable through three methods | `artifacts/pilot/canary/` |
| Who wrote the prompts? | The assistant drafted the pilot prompts; the student approved the pilot-02 prompt before launch; the student writes formal-slice prompts | `operator/decisions.md` D15, D18 |
| Why are the reviewers trustworthy? | Their findings are advisory; one pilot-01 claim was disproved by the snapshots, and the state-oracle concern was settled with a mutant | `artifacts/pilot/pilot-02/evaluation/06-wrong-fix-mutant.md` |
| What did mutation testing show? | mutmut made 47 faults in `serializers.py`; the agent tests killed 40; 6 survivors are equivalent; 1 is a real gap (PATCH without `tag_names`) | `evaluation/07-mutation/triage.md` |
| What does it cost? | About $1.30–1.40 and 5–6 minutes per implementation run; about $1.50 for both reviews | Run manifests |

## If something fails

| Failure | Fallback |
| --- | --- |
| Slides unavailable | Open the PDF export |
| Time cut to 5 minutes | Skip slide 4 (say "we are in step one of the schedule" on slide 3), merge slides 5 and 6 into 45 seconds, and show only two evaluation cards |
