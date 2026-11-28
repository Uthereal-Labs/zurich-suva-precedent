# Pitch Deck

The pitch deck of the team: ten slides, in the look of the web app. The source is one HTML file. The PDF for the submission is built from it.

| File | Use |
| --- | --- |
| `deck.html` | The slides: text, layout and styles. Edit this file. |
| `img/` | Views of the app that the slides show. |
| `fonts/` | Instrument Sans and Geist Mono (SIL Open Font License), the fonts of the app. |
| `render.sh` | Builds the PDF and one picture for each slide. |
| `../KnowledgeObjects_Pitch.pdf` | The built deck. Commit it with each change of `deck.html`. |
| `out/` | Pictures of the slides for review. Not in git. |
| `video/deck-silent.mp4` | The silent demo film for slide 3. Not in git. |

## Present

Open `deck.html` in Chrome and make the window full screen.

| Key | Result |
| --- | --- |
| Right arrow, Space, click | Next slide |
| Left arrow, click on the left quarter | Previous slide |
| Home, End | First slide, last slide |

The address shows the slide number (`deck.html#5`). If `video/deck-silent.mp4` is there, it plays on slide 3 without sound. If the file is not there, slide 3 shows a still picture. The PDF always shows the still picture.

## Change a Slide

1. Find the slide in `deck.html`. Each slide is one `<section class="slide">` below a comment with its number (`<!-- 5 -->`).
2. Change the text. Keep the rules below.
3. Run `make pitch`. The command needs Google Chrome or Chromium. Set `CHROME` if the script does not find it.
4. Open each picture in `pitch/out/` and look at it at full size. Do the checks below.
5. Commit `deck.html`, the changed pictures in `img/` and `KnowledgeObjects_Pitch.pdf` together.

## The Slides

| No. | The one thing the slide says | Numbers come from |
| --- | --- | --- |
| 1 | Nothing slips through. | — |
| 2 | 2'096 rulings in one quarter, about 30 matter to Suva. | The app (April to June 2026); 60 relevance labels for two quarters (`technical_report.md`, section 4); the challenge pitch of Suva (quote) |
| 3 | Precedent reads, grades and drafts. The demo film plays here. | — |
| 4 | How it works: read, grade, write, check. | The app (grade counts 38, 28, 312, 1'718) |
| 5 | Of the rulings Suva kept, Precedent found 9 in 10. | `technical_report.md`, section 5, shortlist (recall, relevant in the top 30) |
| 6 | A lawyer can check each summary line by line. | Section 5, summaries (covered or partly covered); section 2 (950 term pairs) |
| 7 | What we built around Apertus. | Section 2 (case-law graph, FX) and "Target architecture" |
| 8 | Built to learn from the decisions of the lawyers. | Section 5, "What we tried" (triage with and without the earlier decisions of Suva); `src/suva/api/store.py` (event log) |
| 9 | From a summary to the next step. | Section 2, assistant (10 of 10 questions, median 7 s) |
| 10 | The three points again: found, built around Apertus, built to learn. Open source. Team. | Slides 5 to 8 |

## Rules for the Content

- Keep ten slides. The hackathon allows no more.
- Each title is one claim that the slide proves. Do not use a topic as a title.
- A title has no full stop at its end.
- Write for a jury that is not technical: common words, short sentences. Say "of the rulings Suva kept, we found 9 in 10". Do not write "recall", "F2", "harness" or "MCP" on a slide.
- Take each number from `technical_report.md` or from the app, and update the table above. Do not put a number on a slide that these sources do not hold.
- Do not say that a number was measured on Apertus unless section 3 of `technical_report.md` says it.
- Separate what the app does today from what comes next. Slides 8 and 9 have a "Today" column and a "Next" column for this.
- The model steps run on the candidate rulings, not on all rulings of the quarter. Write "candidates" or "shortlisted" where this matters.
- The deck names no company and no product, and shows no company logo. It says "a robust knowledge infrastructure". The team name KnowledgeObjects and the repository names stay.
- Pictures of the app end above the footer line of its sidebar.

## Rules for the Design

- Use the colour variables at the top of `deck.html`. They are the tokens of the web app (`src/web/src/app.css`). Orange means relevant. Topaz means interaction or "next". Do not add colours.
- A colour key is a small square in the colour that it explains (`<i class="key"></i>`, `<i class="key grey"></i>`). Do not write the name of the colour.
- Set each line break by hand with `<br>`, at the end of a phrase. Do this only where the phrase fits the column. Then look at the picture: no line with one word, no label at the end of a line.
- Use one icon family: line icons, 24 × 24 view box, stroke 1.8, as in the web app (Lucide).
- Do not use these: a coloured edge on a rounded card, a small label line above a title, a status pill with a dot, an emoji.
- Keep 32 px or more between two blocks. Keep each block above the footer line (y = 1010 px on the 1920 × 1080 slide).
- Logos come from `src/web/src/assets/`. Do not copy them.

## Pictures of the App

1. Open the app in English at 1920 × 1080.
2. Take the picture of a real ruling. Do not show test data, a tour popover or a loading state.
3. Crop to the part that the slide talks about, save it in `img/` and keep the file below 2 MB.
4. Do not write a caption that says how the picture was made.

## Checks Before You Commit

| Check | How |
| --- | --- |
| The PDF has ten pages of 1920 × 1080 px (1440 × 810 pt) | `pdfinfo KnowledgeObjects_Pitch.pdf` |
| No text is cut off and no block touches the footer | Look at each picture in `pitch/out/` at full size |
| Each number agrees with its source | The table "The Slides" |
| The slides agree with `technical_report.md` | Read section 3 (model) and section 6 (limitations) again |
| The story is in order | Read the ten titles one after the other |
