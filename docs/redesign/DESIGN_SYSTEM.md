# MICEI design system (Checkpoint 1)

Single source of truth: `frontend/src/styles/tokens.css` (type, space, radii, sizes, motion, layers), `frontend/src/themes.css` (colour), `frontend/src/styles/components.css` (component look). Live reference: the **Design system** page in the application (Administration, needs `settings.manage`). Nothing there uses patient data.

## Typeface
Inter (variable, `@fontsource-variable/inter`, bundled, no network). Chosen over Geist, IBM Plex Sans, Source Sans 3 and Plus Jakarta Sans in the concept review for French accents, compact legibility at 12 to 15 px and tabular figures. The earlier Atkinson Hyperlegible font files were removed.

| Role | Size / line | Weight |
|---|---|---|
| KPI figure | 30 / 36 | 600, tabular, -0.022em |
| Page title | 22 / 28 | 600, -0.016em |
| Section / panel title | 16 / 24 | 600 |
| Card title, body | 14 / 20 | 600 / 400 |
| Conversation text | 15 / 22 (16 / 22 on phones) | 400 |
| Table, labels, secondary | 13 / 18 | 400 to 500 |
| Timestamps, metadata | 12 / 16 | 400 |
Inputs are 16 px on phones (no zoom on iOS). No uppercase labels; hierarchy comes from size, weight and space.

## Space, shape, size
4 px grid (4, 8, 12, 16, 20, 24, 32, 40, 48). Radii: 4 (badges, chips), 6 (controls), 8 (panels), 12 (bubbles), 14 (dialogs). No pills except avatars. Heights: control 36 (30 small), 44 on touch, table row 44, top bar 56. Hairline borders instead of shadows. Motion 120 / 180 / 250 ms, one easing curve, disabled under `prefers-reduced-motion`.

## Colour and themes
Brand: **#1088B0** (official MICEI cerulean, from the logo and www.micei.org). It is only 3.95 to 4.1:1 against white, so it is used for charts, icons and accents. **#0B7197** is the accessible interactive colour (white text 5.49:1); hover `#0C6284`.

Three themes, each light and dark = six appearances. A theme sets seed colours only; hover, soft, line, chart ramp and rail colours are derived with `color-mix`.

| Theme | Idea |
|---|---|
| MICEI Blue (default) | white surfaces on a cool neutral ground, cerulean accents, deeper cerulean actions |
| Neutral Graphite | enterprise greys, graphite actions |
| High Contrast | black on white (white on black), black borders, 3 px focus colours |

Semantic colours (staff, AI, waiting, urgent, ok) keep their meaning in every theme and always appear with a word or icon.

**Migration of saved choices.** The 11 earlier themes map to the nearest current theme when read (`migrateTheme` in `theme.ts`): clinical, blue, ocean, emerald, indigo, midnight, amethyst give MICEI Blue; platinum, graphite, champagne give Neutral Graphite; contrast stays. Stored values are not rewritten and the backend still accepts the old names (`THEME_IDS`), so nothing becomes invalid and nobody has to choose again. The browser, the saved account preference and the hospital default all go through the same mapping.

## Verification (run on the real computed values)
- `e2e/contrast.mjs`: 13 colour pairs in each of the six appearances (4.5:1 text, 3:1 borders, focus, graphics) on the Design system page. All pass.
- `e2e/themes.mjs`: axe (WCAG 2.0 to 2.2 AA) on 13 pages in each appearance: 78 views, 0 problems. This check used to print problems without ever failing; it now fails.
- The scan found one real defect (the brand blue used as text in the wordmark, 3.95:1); fixed.

## Data-visualisation palette (validated)
Channel colours (adjacent order whatsapp, webchat, voice, sms, email), checked with the dataviz `validate_palette.js` (adjacent colour-blind separation, normal-vision floor, contrast):
light `#008A6E #257DE0 #D8561A #6A4CE2 #B07800`, dark `#00A888 #338CED #E76624 #9887EF #D28E05`. Tritan separation of the first pair is low (3.9 to 5.2), so charts always carry a legend, tooltip or list as a second encoding. The semantic trio (AI / staff / wait) was **not** validated together with channel colours and fails the normal-vision floor when combined; do not put both on one chart.
Chart rules in use: thin marks, 4px rounded bar ends on the baseline, dashed comparison line, weekend shading, a named peak, sparse series drawn as columns, composition shown as a bar plus a list with the numbers, every chart with a text caption and (headline chart) a table view.
