# Presentation Style Guide

Preferences for this project's slide decks, collected while building the progress-report deck (claude.ai Slides artifact `MaWCq964McpptnDfAgzrPV`). Apply them to every new deck and to the final presentation.

## Fonts

Use fonts installed on the presenting computer. Web fonts, such as Google Fonts, are replaced when the deck is downloaded as PowerPoint, and the replacement changes spacing and line breaks.

| Text | Font | Fallback |
| --- | --- | --- |
| English text: titles, body, labels, eyebrows, table text | Arial | Any sans-serif |
| Code panels only | Consolas | Courier New |
| Chinese text | Microsoft JhengHei (微軟正黑體) | PingFang TC on macOS, then Noto Sans TC |

Rules:

1. Labels use Arial. Consolas is reserved for code panels, so code stands out from the rest of the slide.
2. In PowerPoint, set the two font slots separately: "Latin text" to Arial and "Asian text" to Microsoft JhengHei. Setting Microsoft JhengHei for everything replaces Arial's letters with its own Latin glyphs.
3. In CSS, list Arial first so each character uses the first font that has it:
   - Text: `font-family: Arial, 'Microsoft JhengHei', 'PingFang TC', sans-serif;`
   - Code panels: `font-family: Consolas, 'Courier New', monospace;`
4. Arial has no semibold weight. Headings set to weight 600 render in full bold and run slightly wider, so check headings for extra line wraps after a font change.
5. When the presenting computer is unknown, embed fonts in the file (PowerPoint for Windows: File › Options › Save › "Embed fonts in the file") and bring a PDF export as a backup.

## Theme

- Use one light theme on every slide, including the cover and statement slides.
- Keep the shared color roles: orange for the human, green for ECC components, blue for project-specific checks.

## Layout

- Avoid many lines of text stacked close together. Group related lines in a box.
- When a slide compares two items, such as two pilot runs, give each its own box and make them easy to tell apart: a neutral border for the baseline, and a colored border and light fill for our version.
- Put a label and its statement on one line at the same size, for example "PILOT-01 · ECC's own rule: 'Write a test before each code change.'"
- Lead a comparison slide with the rules that changed and the result; supporting detail goes below or in the speaker notes.
- Keep result lines short, such as a count with its denominator. Move explanations into the speaker notes.
- Avoid oversized numbers that carry little meaning. Show the evidence instead, such as the code or the recorded output.

## Code and evidence

- When explaining a bug and its fix, show one step per panel in the order it happened: the original code, the test written first, the RED output, then the fix with the GREEN result.
- Use real recorded output, shortened if needed, and say in the notes where the full version is kept.
- A live demo is not used in class. Slides show the recorded evidence.

## Structure

- Introduce any tool the audience may not know, such as ECC, on its own slide before using it.
- For a progress report, follow this order: the goal, the whole-project workflow diagram, where we are now on that diagram, what the studied tool is, then the results and next steps.

## Speaker notes

- Write the notes as a Traditional Chinese speech script: Chinese terms first, English in parentheses.
- Use formal language. Avoid casual metaphors, such as calling ECC "a playbook you plug in".
- Start each slide's note with its time marker, for example `2:55–3:50.`, and keep the markers consistent with the run sheet.
- Keep the script in `doc/progress-report/progress-demo-speech-zh.md` and the timeline in `doc/progress-report/progress-demo-runsheet.md`; the deck's notes use the same text.

## Working process

- Show a plan or draft before changing the deck, and wait for approval.
- Re-read the live deck before each update, because it may have been edited in the browser.
