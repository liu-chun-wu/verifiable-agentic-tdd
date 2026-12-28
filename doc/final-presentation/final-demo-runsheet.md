# Final presentation run sheet

Format (course guideline): 15 minutes, 12 minutes of presentation and 3 minutes of questions; slides plus a live demo with a backup video. Deck: `Group_5_Slides.pptx` (submission copy `Group_5_Slides.pdf`). Speech: `final-speech-zh.md`; the deck's speaker notes carry the same text.

## Timeline

| Time | Slide | Content |
| --- | --- | --- |
| 0:00–0:30 | 1 | Title and research question |
| 0:30–1:45 | 2 | The problem: no tests and real ownership bugs; agent TDD claims are hard to check |
| 1:45–2:55 | 3 | Workflow and the three guardrails |
| 2:55–3:40 | 4 | ECC components and the agent runtime |
| 3:40–4:50 | 5 | Test strategy: partitions, boundaries, decision table, oracles |
| 4:50–5:50 | 6 | Tests written vs. code written; the three agent sessions |
| 5:50–7:50 | 7 | One recorded S3 cycle, then the **live demo** (about 1 minute) |
| 7:50–8:50 | 8 | Results of the three slices |
| 8:50–9:50 | 9 | Refactoring example |
| 9:50–10:55 | 10 | AI disclosure |
| 10:55–12:00 | 11 | Lessons, open defects, answer |
| 12:00–15:00 | — | Questions |

## Live demo (slide 7)

The demo follows the Category 3 rule: run the tests, show them failing, fix the code, show them passing. It replays the frozen S3 candidate and needs no AI service or network.

Before class:

1. Open a terminal in the project repository root and set a large font (at least 20 pt) so the back row can read it.
2. Check the environment once: `operator/demo-replay.sh artifacts/slice-03/attempt-01 app01/tests/agent/slice_03` must print `91 passed`, then `8 failed, 28 passed` (about 3 seconds). If the NoteGenius venv is not at `~/ngtdd-workspace/NoteGenius/.venv`, set `NOTEGENIUS_PY` as in the README "How to run" step 3.
3. Type the command in the terminal without pressing Enter, and keep the window one Alt+Tab away from the slides.

During the demo:

1. Press Enter. Point at `== GREEN` and `91 passed`: the agent's fix with the full suite.
2. Point at `== RED`: the script reverted only the implementation change; the same agent tests now fail with `assert 200 == 400` and `assert 201 == 400`, the failures recorded before the fix.
3. Say that the fix is the one line on the slide, and return to the slides.

## Backup video

Record the demo once before class (about 30 seconds): the terminal at the demo font size, the command, and both outputs. Keep the file on the presenting laptop, opened in a player and paused on its first frame. If the live run fails or hangs, switch to the video within 10 seconds and continue with the same words.

## Rebuilding the deck

The deck is generated from `build-slides.js`; edit the script or `final-speech-zh.md`, never the `.pptx` by hand.

```bash
mkdir -p /tmp/slides-build && (cd /tmp/slides-build && npm install pptxgenjs)
NODE_PATH=/tmp/slides-build/node_modules node doc/final-presentation/build-slides.js
soffice --headless --convert-to pdf --outdir doc/final-presentation doc/final-presentation/Group_5_Slides.pptx
```
