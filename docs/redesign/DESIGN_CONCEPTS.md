# Design concepts (Phase 3) and recommendation

Three rendered prototypes, each with 7 screens plus a token sheet: desktop dashboard, desktop inbox, mobile dashboard, mobile conversation list, mobile conversation, contacts, settings. All use synthetic data only. They are static HTML (open `concepts/<A|B|C>/desktop-inbox.html` in a browser); nothing is connected to the backend. Screenshots are in `concepts/<X>/shots/`.

Each prototype was built by a separate design agent, which re-rendered and corrected its own screens. I then looked at the rendered screens myself; the scores below are my judgement from screenshots and a read of the tokens. **No automated accessibility audit, screen-reader test, real-device test or French-length test has been run on any concept.**

## One finding that applies to all three

The authentic MICEI blue `#1088B0` (website `#2495B6`) is too light for white text: white on `#1088B0` is about 4.1:1, below the 4.5:1 that WCAG 2.2 AA needs for normal text. All three agents reached the same fix: keep `#1088B0` for chart colours, icons and accents, and use a slightly deeper cerulean (about `#0B7197` to `#0C7396`, 5.4 to 5.7:1) for filled buttons and links. The logo's own blue is unchanged.

## The concepts

| | A. Clinical Enterprise | B. Communication Workspace | C. Premium Enterprise SaaS |
|---|---|---|---|
| Structure | Light labelled sidebar (232 px, collapses to a rail in the inbox) | 64 px icon rail plus a section list pane | Top bar with grouped menus and a Ctrl+K search, no sidebar |
| Font | IBM Plex Sans | Inter | Geist (+ Geist Mono for IDs) |
| Radii | 4 / 6 / 8 | 6 / 8 / 10 / 12 | 4 / 6 / 8 / 12 |
| Home screen | Supervisor overview | Agent workspace ("Right now", "Today", my queue) | Manager analytics with comparison period |
| Inbox | Queue, thread, collapsible context | Queue, thread, context with AI summary, suggested replies, failed-message retry | Queue, thread, collapsible context, AI draft strip |
| Mobile | Plain, clear; filters in a bottom sheet | Strongest messenger feel: quick-reply chips, actions sheet, AI summary strip | Good analytics (7-day bars, not a shrunk line); chat header is a little crowded |
| Charts | Single area line plus dashed comparison | Stacked daily bars | Thin lines, direct labels, weekend shading, previous-period line, sparklines |

Common to all three, as required: white surfaces, cerulean accents on a neutral background, no dark navy chrome, hairline borders rather than shadows, no cards inside cards, KPI figures in one aligned strip, tabular numerals, and message types told apart by shape and colour (patient, AI reply, staff reply, internal note, system event).

## Scores (0 to 10, my judgement from the rendered screens)

| Criterion | A | B | C |
|---|---|---|---|
| Visual maturity | 7.5 | 8 | 8 |
| Brand compatibility | 7 | 8 | 8 |
| Mobile usability | 7 | 8.5 | 7 |
| Operational efficiency | 8 | 8.5 | 8 |
| Accessibility (by design, untested) | 7 | 7 | 6.5 |
| Consistency | 8 | 8 | 8 |
| Maintainability | 7 | 7 | 7 |
| Distinctiveness | 6 | 6.5 | 7 |

Honest weaknesses seen in the renders:
- **A:** calmest and easiest to read, but the least ownable; the logo's text is unreadable at sidebar size; no dark theme.
- **B:** the icon-only rail hides labels, and with 43 pages a non-technical employee needs labelled navigation; the inbox is dense; the logo text is faint at small sizes.
- **C:** best analytics, most distinctive structure, but a top bar with five dropdown groups hides the page list, and its accessibility is the least settled (small grey-on-white text in places).
- **All:** the official logo is mostly a round mark with a thin wordmark, so it needs its own treatment at small sizes. None has a dark theme designed yet. All three look related because the brand rules (white, cerulean, no navy) leave a narrow space; "distinctive" will come from typography, the chat design and the charts, not from colour.

## Recommendation

Choose **B as the base direction**, because the unified inbox and the phone experience are what employees use all day and B's inbox and mobile chat are the strongest. Combine it with two things from the others:

1. **A's labelled, collapsible sidebar for navigation**, instead of B's icon-only rail. Forty-three pages in six sections need visible labels for non-technical staff, and the sidebar can collapse to B's rail inside the Inbox.
2. **C's analytics language** (KPI strip with sparklines, thin lines with direct labels, comparison period, weekend shading) for dashboards and reports.

Font: **Inter** (already installed in the project as a variable font, covers French accents, good tabular figures) unless you prefer Geist or IBM Plex.

If you prefer one pure direction: **A** is the safest and calmest, **C** is the most distinctive and best for management dashboards.

## Decision needed from you

Choose a direction before any application code changes: **A**, **B**, **C**, or **B with A's sidebar and C's analytics (recommended)**. Also confirm or change:

- Primary button colour: deeper cerulean `#0B7197` (passes AA) with `#1088B0` for accents. (Using plain `#1088B0` for buttons would fail contrast.)
- The 11 colour themes: keep only **MICEI Blue (default), a neutral/graphite option, and High Contrast**, and retire the rest. Or keep all and rebuild each. (My suggestion: fewer themes.)
- Dark theme: design it as a proper second theme from the same tokens (yes by default).
