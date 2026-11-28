# Web app: design and build rules

These rules apply to people and to coding agents that change the web app. Read them before you edit a screen.
[`README.md`](README.md) tells you how to run the app and where the data comes from.

## The users and the job

| Item | Fact |
| --- | --- |
| Users | The legal experts of Suva. They are lawyers, not software specialists. They read carefully. |
| Device | A desktop screen. German and French are the working languages. |
| Job | Each Monday: see which new rulings are relevant, check the reasons, edit and approve the two summaries. |
| What they doubt | That every relevant ruling was found, and that a summary is legally exact. |

Each design decision must make the job faster or must answer one of the two doubts. The app answers them with
proof on the screen: every ruling is accounted for with its reason, and every sentence of a summary links to its
consideration in the original text.

## Before you add or change a screen

1. Write one sentence: which question of the user does the screen answer. One screen answers one question.
2. Sort each element into a layer, then build.

| Layer | Test | Place |
| --- | --- | --- |
| Act | The user needs it to decide or act now. | Visible. |
| Trust | Some users need it to believe the result. | One click away: a tab, a hover card, an expander. |
| Audit | A user needs it to check the system afterwards. | The History tab or the filter "All" of the Briefing. |
| None | Nobody asked for it. | Do not build it. |

3. Do not collapse a grade, an error, the reason for an exclusion, or a caveat on a number.
4. After the first render, read each text element alone. Delete it when the user would act the same without it.

## Structure

| Depth | Screen | Rule |
| --- | --- | --- |
| List | Briefing, Legal navigation | Dense rows that the user can sort and scan. No cards for more than ten items. A Briefing row reads like a note: grade, ruling and court, what the ruling decides (the gist of its Knowledge objects) with its main acts, its topic and "Open". A rejected ruling whose gist sees a direct angle for Suva has the flag "Prüfen" (an ink outline with an eye, Tag tone `check`): a hint to open it first, never a change of the grade. The filter "Suva-Bezug" shows the rejected rulings with a direct or indirect gist angle. |
| Item | The reading pane | Three compact view tabs on top (Summary, Original ruling, History), each with a short hint of what it holds. Order: identity, title, case-law alert, relevance, summaries. Actions stay in the bottom bar. |
| Source | Original ruling, History | Each claim on the item links here. |

The app opens with real data. The Briefing is in tabs: the first tab ("Urteile") is the list, and each ruling that
the lawyer opens gets a folder tab after it, with the full reading pane. Drag a ruling tab to move it; J/K in a
ruling tab moves to the next ruling in the same tab. The top strip shows the quarter on an axis of decision dates: one square for each accepted
ruling (grade 4 or 3), one bar below the axis for the volume that was rejected: bright for grade 2 (worth a look),
faint for grade 1. The title counts the
accepted rulings (grade 4 and 3); an orange band sweeps across it when the app opens and when the cover lands. The live clock sits at the bottom of the band under the logo, in two cards of light frosted glass: the flag of the viewer and the short date, then the time on white flip cards with dark teal digits (one card each for hours, minutes and seconds; a new value rolls into place). The time card has the height of a grade tile and ends on their line. The lip on the bottom
edge of the band (white, with a hairline) folds the strip into one summary line (a thin bar for each day and the counts). The full timeline is
the default on every load.

Each ruling has one grade from 1 to 4, and the grade is the only decision: 4 and 3 are accepted (the submitted
list), 2 is rejected but worth a look, 1 is rejected. An expert overrules by a change of the grade.

## Visual language

The tokens are in [`src/app.css`](src/app.css). Use the tokens. Do not add a colour.

| Token | Meaning | Rule |
| --- | --- | --- |
| `orange` | Accepted | Suva's orange: full for grade 4, an edge for grade 3. Use it only for relevance marks and the Suva wordmark. One exception: the orange sweep across the strip title (see "Motion"). |
| `hatch` (utility) | Grade 2: worth a look | Suva's hatching. Use it only for this grade. The list and the pane use the hatch; the top strip shows grade 2 in its compact form, a bright bar below the axis. |
| `vol` | Grade 1: rejected | Grey. |
| `topaz`, `topaz-ink`, `topaz-soft` | Interaction | Selection, focus, links, primary button. Never a grade. |
| `ink`, `text`, `muted`, `faint`, `line`, `panel` | Text and surfaces | White ground. Hairlines separate regions. |
| `ok`, `bad` | Approved, error | Not a brand colour. |
| `surface`, `on-ink`, `on-topaz`, `on-topaz-badge`, `topaz-hover` | Ground and text on a fill | `surface` is the white ground; `on-*` is the text on an ink or topaz fill. |
| `line-dashed`, `axis` | Edges | The dashed edge of waiting actions; the axis of the top strip. |
| `shadow-float`, `shadow-dialog` | Floating layer | Menus and previews; dialogs. |

- Type: Instrument Sans for all text. Geist Mono (class `case`) only for case numbers and identifiers.
- Numbers: class `num` (tabular figures). Show the scale with the number: "148 of 150".
- A grade is an 11 px square (`StatusSquare`: orange, orange edge, hatch or grey) and its word. Do not use a dot with a label in a pill.
- Do not use shadows (except on a floating layer), gradients, emoji, a coloured edge on a rounded box, or a
  small label above a heading.
- Exceptions of the hero band (class `.hero` in `src/app.css`): the band across the brand cell and the top strip
  and the cover page use the Suva gradient of the `hero-*` tokens and frosted glass (`.glass`). Ask Precedent uses
  frosted glass over a soft topaz glow, with a thin topaz line on top; it has no orange. The live clock of the cover
  page shows the flag of the viewer's country, from the time zone of the device.
- Icons: `lucide-react`, 14 to 16 px, stroke 1.6, on actions only. An icon-only button has a tooltip.
- Motion: less than 200 ms (except the hero exceptions of "Motion"), `var(--ease-out-soft)`, `scale(0.97)` on press. Do not animate keyboard moves or
  rows. Use the class `enter` only for the first paint of a page and for a change of the open ruling.
- Shared parts: the primitives in [`src/components/ui`](src/components/ui) (Button, IconButton, LinkButton,
  Segmented, Tag, StatusSquare, Field, TextArea, ColumnLabel, SortHeader, Tip, TipTerm, Dialog, Menu, Slider, Popover, Chip, SourceLink, WordDiff). They
  hold the classes `.btn`, `.seg`, `.tag`, `.th`, `.field`, `.tip`. The headings use `.h-page` and `.h-sec`.
  Use them before you write new styles.

## Motion

Motion shows a change of state or confirms an action. It does not decorate. The parts are in
[`src/components/ui/Motion.tsx`](src/components/ui/Motion.tsx). Easing is `var(--ease-out-soft)`. An exit is shorter than its
entrance. Keyboard moves in a list do not animate. When the system asks for reduced motion, nothing moves.

The rows marked "hero exception" are the only motion that decorates, repeats or runs longer than 200 ms: the title
entrance, the orange sweep, the glint and the clock colons. Each one stops when the system asks for reduced motion.

| Trigger | What moves | Duration |
| --- | --- | --- |
| Change of the pane view | The chosen view tab turns topaz (edge and soft fill); the content fades in. | 180 ms; 120 ms |
| Change of a `.seg` option | The dark pill slides; the label colour changes. | 180 ms; 120 ms |
| Open a ruling tab | The tab fades in; the ruling cross-fades over the list, which stays mounted and keeps its scroll position. | 180 ms; exit 120 ms |
| Clock card changes | The new value rolls gently down into place; the old one slides on and fades. | 450 ms |
| Fold or unfold the strip | The summary line grows while the timeline shrinks, so the band edge moves in one motion; the brand logos cross-fade. | 200 ms |
| Open another ruling | The pane content changes at once. | none |
| Approve | The check draws itself; the label fades; the tab moves to the next ruling. | 220 ms; 160 ms; after 350 ms |
| Change of a grade | The square in the top strip pops once (scale 1.3); the strip counts roll. | 260 ms; 200 ms |
| First load of the app | The columns of the top strip appear from left to right. | 450 ms at most |
| Hover or choice of a day | The other columns dim. | 100 ms; 150 ms |
| Change of a rule | The counts roll; new rows of the list rise 4 px, 30 ms apart. | 200 ms; 180 ms |
| Edit of a summary, diff, "more" | The content fades; the column height follows. | 120 ms; 180 ms (200 ms for "more") |
| Tooltip, citation preview | Fade and scale from 0.97 at the trigger. No motion between neighbours. | 120 ms |
| Toast | Rises 8 px in; fades out. It leaves after 5 s, or 8 s with an action. | 180 ms; 120 ms |
| Dialog, menu | The backdrop fades; the popup scales from 0.98. | 150 ms; 180 ms |
| Press on a button | Scale 0.97. | 120 ms |
| App opens, cover lands (hero exception) | The strip title rises 8 px and fades in; a band of orange sweeps across its letters from left to right. | 450 ms; 1.8 s |
| "Precedent fragen" at rest (hero exception) | A soft light glints across the button from left to right. | every 15 s |
| Live clock (hero exception) | The colons blink. | every 1 s |
| Jump from a citation | The paragraph keeps a highlight and a bar at its left, then both fade. | 1.2 s, then 1.6 s |

## Text

| Element | Rule |
| --- | --- |
| Navigation | One or two words. A noun that the lawyers use. |
| Button | A verb. It says exactly what happens. |
| Heading | The object or the result. Five words at most. |
| Sentence below a heading | Only when a first-time user would act wrongly without it. |
| Tooltip | Explains a term or a disabled control in one line. |
| Vocabulary | The words of the field (Erwägung, Rechtsgebiet, Freigeben). No system words (pipeline, ledger, agent). |

- All interface text is in [`src/lib/i18n`](src/lib/i18n), one file for each language. Add each key to German, French and English.
  Write the French as its own text, in Swiss legal French.
- The summaries keep their own language. The app never translates them.
- Use the same word for the same thing on every screen.

## Honest data

- Calculate every figure from the exported data. Do not type a number into a component.
- Show only content that has a source. Do not show samples, examples or simulated results.
- When data is missing, say that it is pending. Do not show a zero or an empty box.
- Use the Knowledge Object mark (`KoMark`) only where the screen shows data from `knowledge`. Use it in five places only: the citation preview, the "Rechtssätze" block, the History step, the novelty word on the case-law page and the Export chip.

## Code

The rules below keep the app easy to change. `npm run check` (pre-commit and CI) enforces the rules marked ✓.

### Stack

Vite, React 19 with the React Compiler, TypeScript, Tailwind CSS v4, Base UI (`@base-ui/react`) for dialogs, menus, tooltips and sliders,
TanStack Query for server data, `react-router` for pages. Add a dependency only when it removes meaningful code. Pin
the exact version, use a version that is at least two weeks old, and report it in the pull request.

### Data from the API

| Rule | Check |
| --- | --- |
| The backend (`src/suva/api`) is the only source of data. Components never hold data: no lists of rulings, figures or texts of content in a component. | review |
| API types come only from the generated `src/api/schema.ts` (`make openapi`), through the names in `src/api/types.ts`. Do not write an interface or type that copies an API shape. | ✓ test |
| Only `src/api` calls the network. Components use its query and mutation hooks. | ✓ lint (`fetch`) |
| Do not edit `src/api/schema.ts` or `openapi.json` by hand. Change the Pydantic model, then run `make openapi`. | ✓ CI diff |
| An error of the API carries a `code`. Show the text for that code from `i18n`; never show the raw message. | review |

### State

Choose the first place that fits:

1. Derive it during render from data that you already have.
2. The URL (`useSearchParams`): what a link must reopen, such as the open ruling (`u`) and the filter (`f`).
3. Server state: TanStack Query hooks from `src/api`. Mutations update the cache; do not copy server data into
   local state.
4. Local component state (`useState`) for what one component shows.
5. Context only for values that the whole app reads: language, quarter.

Do not use `localStorage` for data (✓ lint). The language choice is a viewer preference and may stay there.
The cover page and the guided tour keep a "seen" flag in `sessionStorage` (`components/shell/coverSeen.ts`): the
flag ends with the session.

### Theme

| Rule | Check |
| --- | --- |
| Every design value is a token in the `@theme` block of `src/app.css`: colours, fonts, radii, shadows, durations and easings. A component uses the token, never the value. | ✓ test (colours) |
| A token names what it means (`--color-relevant`, `--color-surface`), not how it looks. The section "Visual language" says where each token is used. | review |
| Tailwind's own palette (`bg-white`, `text-gray-500`) is not used: `--color-*: initial` turns it off in `@theme`. | ✓ test |
| A new token needs a reason in the pull request. Prefer an existing token. | review |

### Components

Three layers. A file imports only from its own layer or the layers below it.

| Layer | Folder | Content |
| --- | --- | --- |
| UI | `src/components/ui/` | The primitives of the design: Button, IconButton, Status (square and word), Tag, Segmented, Tooltip, Dialog, Menu, Field, Table header. They wrap Base UI and hold the class names and variants. No data, no API, no i18n keys of a feature. |
| Feature | `src/components/<feature>/` | Parts of one job: the ruling pane, the top strip, the rule editor. They compose UI primitives and read data through `src/api` hooks. |
| Page | `src/pages/` | One page answers one question (see "Before you add or change a screen"). It composes feature components and owns the URL state. |

- Only `src/components/ui` imports `@base-ui/react` (✓ lint). A page or a feature uses the wrapper.
- A variant is a prop of the primitive (`<Button variant="primary" size="sm">`), not a class string at the call site.
  When the same class string appears in two places, make it a primitive or a variant.
- Props are typed in the component file. Use named exports only (✓ lint).

### Files and logic

| Rule | Check |
| --- | --- |
| One exported component per file; a file has at most 300 lines. Split a screen by its layers (Act, Trust, Audit). | ✓ lint |
| Pure logic (sorting, counting, formatting) goes in `src/lib` as functions with a Vitest test next to it. | review |
| Hooks follow the rules of hooks; effects list all their dependencies; do not set state in an effect. | ✓ lint |
| The React Compiler memoizes every component and hook. Do not use `useMemo`, `useCallback` or `memo`. | ✓ lint |
| The compiler must compile each component and hook. The check fails when it skips one (a bailout); fix the cause, such as a mutation or a ref read during render. | ✓ build |
| Lists use a stable key, never the array index. | ✓ lint |
| Interactive elements are buttons, links or Base UI parts, with a label; no `tabIndex` or click handlers on plain elements. | ✓ lint |
| All interface text is in `src/lib/i18n` (`de.ts`, `fr.ts`, `en.ts`); TypeScript checks that French and English have every German key. | ✓ tsc |
| Do not disable a lint rule in a comment. Fix the code. A rule that is wrong for this app changes in `.oxlintrc.jsonc`, with the reason in the pull request. | ✓ lint |

The rules apply to every file. The only exception for a file in `.oxlintrc.jsonc` is the language choice in
`localStorage` (see "State"). Do not add an exception for a file.

## Checks before you open a pull request

1. `npm run check` passes (type check, lint, tests, build).
2. Run each changed flow in a real browser at 1440 px width, in German and in French: open a ruling, follow a
   consideration link, edit and approve a summary, undo, change a grade, filter and search.
3. Read the rendered screen. Check that no text is clipped, wraps badly or repeats.
4. Do the delete pass of the section "Before you add or change a screen". List the deleted elements in the
   pull request.
