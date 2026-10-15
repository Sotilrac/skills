---
name: html-deck
description: Build slide decks as single-file Bento presentations (.bento.html, https://bento.page). The deck is plain JSON inside the file, so you author the document, splice it in with the bundled script, and the file includes its own viewer, editor, presenter, PDF export and speaker notes. Use whenever the user wants a presentation, slides, a deck, a talk, a pitch, a keynote, or a slideshow in HTML instead of PPTX, Keynote or Google Slides, or asks to edit an existing .bento.html. Ships a CLI (fetch, extract, splice, fonts, check with real-browser validation and per-slide screenshots, grammars, unpack), a generator template, and the bento format guide.
---

# HTML deck (Bento)

A deck is one `.bento.html` file. The Bento app (viewer, editor, presenter, PDF export) is the file; the presentation is a JSON document in a single block near the top:

```html
<script type="application/bento+json" id="bento-doc">{ "format": "bento/slides", ... }</script>
```

You author that JSON and splice it in. Everything else in the file stays as downloaded. The result opens locally, deploys to any static host, and runs in any current browser with no install.

## Files shipped with this skill

- `${CLAUDE_SKILL_DIR}/scripts/bento.mjs`: the CLI. `fetch` downloads the app, `extract` pulls the JSON out of a deck, `splice` writes it back with the right escaping and an offline lint, `fonts` embeds Google Fonts as woff2 assets, `check` opens the deck in headless Chromium, runs the runtime validator and screenshots every slide (`--hidden` includes hidden slides), `diff` lists what changed between two decks, `grammars` lists the code grammars, `unpack` inflates the app runtime for reading.
- `${CLAUDE_SKILL_DIR}/template/build.mjs`: a generator starter. Presets for type and color, layout helpers with the column arithmetic done, three slides. Copy it into the deck folder and edit.
- `${CLAUDE_SKILL_DIR}/references/bento-agents.md`: the bento/slides format guide (element types, fx, morph, charts, tables, states, layout arithmetic, gotchas). Read it once before authoring; refer back for exact field names. The live copy is https://bento.page/agents.md.

## Inputs to ask for before authoring

This skill does not invent aesthetics. A guessed aesthetic reads as generic, so get three things from the user first, and ask for any that are missing:

- The feel, in one sentence: technical, editorial, corporate, minimalist, playful, academic.
- The color palette, as hex values or a description concrete enough to translate ("dark, warm, one amber accent"): one dominant color at 60-70% of the visual weight, one or two supporting tones, one sharp accent.
- A typography direction: serif or sans, display or utilitarian. If the user has no opinion, pick one pairing and commit to it.

Also check the source material for anything that is a number series, a comparison grid, a process, or a photo. Each of those maps to a specific bento feature (see "Map material to features").

## Workflow

1. Draft in markdown first, one section per slide. Annotate structure and emphasis inline (`[cover]`, `[3-col]`, `[dark]`, `[chart: revenue by year]`, `[table]`, `[morph from prev]`, `**key phrase**`), and write no JSON yet.
2. Review the markdown as a deck. Five "title + three columns" slides share a layout, and so do two "big quote + attribution" slides. Mark the few slides that deserve a contrasting background. Where consecutive slides show the same thing changing, mark a morph.
3. Set up the folder.
   ```bash
   mkdir my-deck && cd my-deck
   node ${CLAUDE_SKILL_DIR}/scripts/bento.mjs fetch "My Deck.bento.html"
   cp ${CLAUDE_SKILL_DIR}/template/build.mjs .
   node ${CLAUDE_SKILL_DIR}/scripts/bento.mjs fonts "Instrument Serif:400,400i" "IBM Plex Sans:400,600" > fonts.json   # only if not using system stacks
   ```
4. Write a generator that emits the JSON. A fresh document omits `docId` and `collab`; the app mints both on first open. In `build.mjs`, define the palette, the type presets and the layout helpers first (the chassis), then instantiate each slide against them. Hand-written element JSON for a dozen slides runs to a thousand lines of repeated fields with styles that drift; a generator keeps every `h2` identical and every id deterministic. For a two-slide edit to an existing deck, editing the extracted JSON directly is fine.
5. Build, splice, check.
   ```bash
   node build.mjs > doc.json
   node ${CLAUDE_SKILL_DIR}/scripts/bento.mjs splice "My Deck.bento.html" doc.json
   node ${CLAUDE_SKILL_DIR}/scripts/bento.mjs check "My Deck.bento.html" --shots shots/
   ```
   `splice` lints offline (required fields, ids, links, asset refs, margins, code grammars). `check` runs the real `window.bento.validate()` (text overflow, unknown keys, unrenderable chart options, fonts not embedded) and writes one PNG per slide. Look at every screenshot: overflowing text, a title that wrapped to three lines and two elements crowding each other are all invisible in the JSON and obvious on screen. Fix and repeat until the deck is clean.
6. Hand over. The user opens the file in a browser (`xdg-open`, `open`, `start`) and it boots into the editor with the deck loaded. `#present` on the URL starts the show, and PDF export and speaker view are in the app. For an audience copy that opens straight into the show with no editor, make a player file: `bento.mjs player deck.bento.html handout.bento.html` sets `readonly: true` and strips any collab keys. `template: true` is the other file mode: every open mints a fresh deck, which suits a starter you hand out.

## Editing an existing deck

```bash
node ${CLAUDE_SKILL_DIR}/scripts/bento.mjs extract deck.bento.html > doc.json
# edit doc.json (or regenerate it), then
node ${CLAUDE_SKILL_DIR}/scripts/bento.mjs splice deck.bento.html doc.json
```

Without a shell (a chat session), the round trip goes through the app: the user copies the JSON out with Save, Copy document JSON, you return a full replacement document, and they paste it back with Save, Replace from JSON (undoable). In the browser console `window.bento.doc` reads and `window.bento.loadDoc(json)` writes.

When the user edits a generated deck in the app and hands it back, the generator is now stale: the next build would overwrite their work. Diff their file against your last build, fold each change into the generator, rebuild, and diff again until only intended differences remain.

```bash
node ${CLAUDE_SKILL_DIR}/scripts/bento.mjs diff deck.bento.html ~/Downloads/edited.bento.html
```

Either side can be a `.bento.html` or a `doc.json`. It reports slide order, added and removed slides and elements, and every changed field by path (`[s04] s04-body.w: 820 => 1088`, `[s11] s11-table.rows[0].cells[1].html`), with long text as a word diff (`[-old-]{+new+}`). The app gives elements created in the editor random ids (`t-mv8ymd1l-nso9nm`); when one matches a removed element, the diff reports it as re-created, so you can keep your stable id. Keys the app rewrites on every save (`modified`, `docId`, `blobs`, `$schema`) are skipped, and `collab` is reported without its secrets.

- Look at `collab` before reading further. If the document has a `collab` key with `ownerPriv`, `writerPriv` or `invite`, the file contains live-session credentials, and anyone who gets the file or its JSON can join and write. Tell the user before continuing, since they may not know the deck is shared. A read-only copy (Save menu, Save read-only copy) has no keys in it, and `extract` prints a warning when it sees them.
- Keep `docId` as it is: it is the document's identity. Fresh decks omit it and the app mints one.
- Read `doc.size` and `doc.theme`, and reuse existing element ids where the content is the same so edits morph.

## Canvas and type scale

Canonical canvas is 1280×720 with 96px side margins, so the content band is x 96–1184 (1088 wide). The arithmetic is done:

| Split | Width | x positions | Gutter |
|---|---|---|---|
| 2 columns | 528 | 96, 656 | 32 |
| 3 columns | 340 | 96, 470, 844 | 34 |
| 4 columns | 254 | 96, 374, 652, 930 | 24 |
| 60 / 40 | 624 / 432 | 96, 752 | 32 |

Title band `y:72 h:84`, content from `y:208`, bottom margin 96 leaves 416px of content height.

Safe type scale at 1280×720: 18–22px body, 40–56px section titles, 76–140px display and cover. Positions are absolute pixels and the JSON cannot tell you how tall a text box renders, so size generously and let `check` report overflow, or call `window.bento.measure({html, w, fontSize, lineHeight})` in the open deck's console for the exact height.

## Map material to features

Each kind of content has a dedicated element; bullets on every slide waste them.

| Material | Use |
|---|---|
| Numbers to compare (trend, magnitude, share) | `chart` element: bar, line, pie, scatter. Bar and line series data are plain numbers; color by series; template formatters only. |
| Comparison, spec, pricing, feature grid | `table` element with column weights and one `style` object. Use a chart for trends. |
| Consecutive slides where the same thing changes | Morph: same element `id` (or `morphId`) on both slides, `transition: "morph"` on the later one. Position, size and color tween. |
| A detail to drill into on request | State slide: `stateOf: "<parent-id>"` plus an element `link`. Arrow keys skip it; the left arrow returns to the parent. |
| Appendix or backup material | `hidden: true`. Skipped in the show and PDF, reachable by `link`. |
| A headline number | Big text plus `fx: { countUp: true }`. |
| Full-bleed photo | Image at 0,0,1280,720 with `fit: "cover"`, a scrim rect, text on top. Optional slow ken-burns. |
| Sequence, flow, timeline | Line or `path` shapes, connectors with `from`/`to`, or morph a highlight through the steps. |
| Code | `code` element with `grammarName` set: `py`, `sh`, `ts`, `rust`, `sql`, `diff` and 70-odd more (`bento.mjs grammars`). Unset means `js`, which reads `#` as an operator and an apostrophe in a comment as the start of a string. Shared ids morph code token by token between slides. |
| Slide numbers, title, date, author | Tokens in text: `{{page}}`, `{{pages}}`, `{{title}}`, `{{author}}` from `doc.meta`. Never type these facts by hand. `{{date}}` is the day the file is opened, so type a meeting date literally. |

Motion is signal, like color: morph where one element continues across slides, one ambient moment on the cover, count-up on the one number that matters. When everything moves, none of it reads as emphasis.

## Consistency discipline

- Every title, body block, eyebrow, stat and footnote comes from one preset helper in the generator. Two elements with the same purpose share a helper; if you have typed the same `fontSize`/`color`/`lineHeight` twice by hand, extract it.
- Slides with the same shape share a layout helper: four three-column slides are four `threeCol()` calls, and the differences live in the content.
- Chrome keeps stable ids. Deck title, section label and page number get the same id on every slide so they morph in place. Use slide ids `s01`, `s02`, ..., element ids `s03-title`, `s03-body` for slide-local content, and `chrome-page`, `chrome-title` for the shared furniture.
- A background change should mean something. A light background in a mostly-dark deck marks a slide as different and important (section divider, key stat, call to action); if every slide has its own background, none of them stand out.
- Repeat at most one piece of chrome (deck title, section name or page number), or none. Brand, section, page and date on every slide is clutter.
- Every slide has speaker notes. `notes` is a required field and doubles as the talk track, so write the point the slide makes, in the words you would say.
- Set `role` (`title`, `subtitle`, `body`, `kicker`) on text elements so the editor's layouts can restyle the deck later without retyping.

## Design guardrails

These apply to every deck:

- Pick colors for this topic. A palette that would suit a dentist and a crypto pitch equally is too generic, and blue is the default to avoid.
- Give one color dominance and one the accent role; three or more colors at equal weight read as noise. `theme.accent` seeds the chart palette, so choose it with the charts in mind.
- Left-align body text. Center only titles and cover slides.
- Give every slide a visual anchor: a stat, a chart, a framed quote, a pulled phrase, a shape in the accent color. Text-only slides are forgettable.
- Keep strong size contrast: titles at 48px or more over 18–22px body. When the two are close in size, the hierarchy collapses.
- Leave the space under a title empty. An accent line there is a hallmark of generated slide filler; use whitespace or a background shift.
- Commit to one motif, such as a rule color, a shape or a chrome pattern, and repeat it on every slide.
- Keep the 96px margins and leave room around elements.
- Check contrast: shapes and text must read against the background they sit on, including scrims over photos.

## Assets

- Fonts are embedded in the file or fall back silently. A `fontFamily` naming a face the document doesn't embed falls back to the next entry in the stack with no warning, and it looks right on your machine because you have the font. Either embed (`bento.mjs fonts` produces `assets` + `fonts` entries; the template merges `fonts.json`) or name a system stack and mean it. Always write a full stack: `"'Fraunces', Georgia, serif"`. Two families max, three with a mono for code.
- Images go in `doc.assets` as data URIs, referenced as `"asset:<key>"`, so the file stays self-contained. Resize photos to a few hundred KB each before embedding.
- Icons are FontAwesome SVG, inlined. Paste the icon's raw SVG into a `svg` element's `markup`, or put recurring icons in `doc.assets` and reference them with `asset`. Set `fill` explicitly in the markup. Use one FontAwesome variant per deck (solid, regular or light), since mixed weights look sloppy, and size the element to the local type scale.
- Google Fonts latin subsets omit arrows and many symbols, so "→" in an embedded face falls back to a system font mid-line. Write the word, or draw the arrow as a `line` shape with `lineEnd: "arrow"`.
- Video and audio are `media` elements. Embed only short clips as data URIs; link big files by URL with a poster. Autoplay runs only in present mode and needs `muted: true`.

## Code highlighting

The runtime tokenizes code itself, and code morphs depend on its token spans, so a highlighter library injected into the page would break them. Two settings control highlighting:

- `grammarName` on each `code` element picks the grammar. The splice lint warns when it is missing and errors when the name is not built in (`py` works, `python` does not).
- `theme.codePalette` sets the token colors for the deck: `c` comments, `s` strings, `n` numbers, `k` keywords, `f` calls, `p` punctuation, `a` and `d` diff added and removed. The defaults are tuned for a dark panel, so set it when code is on a light panel.

The schema also lists `grammarAssetId`, `themeAssetId` and `themeName`. In runtime 1.0.18 only `grammarName` affects rendering; the two asset ids are kept with the document's assets and the renderer loads no custom grammar from them.

## Text html

Text and table cells take a small inline subset: `<b>`, `<i>`, `<br>`. A `style` attribute on a `<span>` or `<b>` is dropped without a warning, so per-word color or font changes need their own element, or `color` on a table cell.

## When the guide does not cover something

Check, in this order:

1. `window.bento.schema()` in the open deck, or https://bento.page/schema/slides.json: every property each element accepts.
2. `bento.mjs check`: `validate()` names any key the runtime ignores.
3. `bento.mjs unpack deck.bento.html rt/` writes the app runtime as `bento-slides.js` and `bento-slides.css`. Search it for the property name to see what the renderer does with it.

## Checks before handing over

- [ ] Every screenshot from `check` looked at (`--hidden` for appendix slides), no overflow or crowding, `validate()` clean above `info`.
- [ ] Every `code` element has a `grammarName`.
- [ ] Numbers that should be a chart are a chart; grids that should be a table are a table.
- [ ] Consecutive slides about one subject share ids and `transition: "morph"`.
- [ ] One accent, two typefaces, 96px margins, right-most x ≤ 1184.
- [ ] Fonts embedded or a system stack named on purpose.
- [ ] Speaker notes on every slide.
- [ ] No `collab` keys in a file that is about to be sent around.
