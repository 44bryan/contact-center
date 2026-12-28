# UI/UX redesign audit (Phases 1 and 2)

Branch: `feature/ui-reconstruction` (from `audit/independent-rc` at `025fe32`). Nothing in the application has been changed yet.
All screenshots use synthetic data. Baseline images: `docs/redesign/baseline/` (every page, 1440 px and 390 px wide, light theme). The full set (5 sizes x light/dark) was captured with `frontend/e2e/audit.mjs` and is kept locally.

## 1. What exists (verified in the repository)

| Item | Finding |
|---|---|
| Stack | React 18, TypeScript, Vite 6, Tailwind 3 (utilities only), TanStack Query 5, Recharts 2.13, lucide-react, Inter variable font installed (the app actually loads "Atkinson Hyperlegible Next") |
| Size | 21 page files, 16 component files, one 335-line `index.css` of very long minified-style lines, plus `themes.css` |
| Routes | 43 navigation pages in 6 sections (see `FRONTEND_ROUTE_INVENTORY.md`), plus sign-in, wall display and the public web-chat widget |
| Themes | 11 colour themes (MICEI Signature, MICEI Blue, Ocean, Emerald, Royal Indigo, Platinum, Midnight, Graphite, Champagne, Amethyst, High Contrast), each with light and dark; default "MICEI Blue" |
| Access | RBAC by permission per route; restricted accounts see only Overview, Inbox, My Account and Appearance |
| Tests available | 29 browser scripts (`scripts/e2e.sh`), plus `e2e/audit.mjs` (responsive audit) |

## 2. Brand finding (important)

The hospital's real identity, measured from www.micei.org and the official logo file:

- Main brand colour: **cerulean blue about `#1088B0`** (the website's buttons and headings use `#2495B6`, links `#0F8BB4`). Logo outline and shadow tone: `#086088`.
- The website is white, light grey and cerulean, with dark teal-navy only for a thin notice bar.

The application does **not** use this colour. Its default "MICEI Blue" theme uses a royal-blue button colour on a heavy dark-navy sidebar; the product mark uses navy `#102A43` and teal `#0F766E`, which come from the earlier "Connect AI" product logo, not from the hospital. This is the single biggest brand mismatch and the reason the system feels foreign next to micei.org.

## 3. Problems found (from rendered screenshots, ranked)

1. **Brand and colour:** wrong blue, a very large dark-navy sidebar that fills a fifth of the screen on desktop, eleven themes that dilute the identity.
2. **Page chrome is overloaded:** the top bar carries breadcrumb, a "Demo data" badge, connection state, search, availability, language, dark mode, theme palette, notifications and the user name, all at the same visual weight. Page toolbars repeat the same pattern (up to 8 controls in one row on Overview).
3. **Everything sits in a bordered card:** panels inside panels, many with large empty areas (a 600 px-wide chart card containing a single line; empty states in tall boxes).
4. **Typography has no clear hierarchy:** one font, headings and labels at nearly the same weight, KPI numbers in a decorative bold, small grey metadata everywhere; no defined type scale across pages.
5. **Tables carry too many actions:** Users and Roles shows four equal buttons on every row; sort buttons and row actions have the same look as primary actions.
6. **Charts are unfinished:** a single spike line with a mostly empty plot, heat map squares without labels, legends far from the data. Synthetic test data exposes this, but the chart styling is also generic.
7. **Mobile:** after the earlier responsive work (branch `feature/responsive-redesign`) there is no sideways scrolling and touch sizes are 44 px, but the layouts are still desktop pages stacked in one column. The Inbox is the only purpose-built mobile experience.
8. **Tabs:** one tab style is used for every purpose (page sections, inbox status, filters, view switching), so a reader cannot tell navigation from filtering; long tab rows scroll on phones. (A full inventory of tab uses is part of Phase 6.)
9. **Inbox desktop:** the queue column carries six filters at once; the conversation header carries status chips, SLA, window state and four buttons; message bubbles are large, rounded and tinted; the composer is a plain box with the send button below it on small screens.
10. **Settings and forms:** long single-column forms without grouping, repeated field patterns, inconsistent control heights.

## 4. What is already good and must be kept

- Information architecture by task (Workspace, Patient engagement, Marketing, AI and automation, Analytics, Administration).
- Permissions, French/English strings, honest delivery labels ("simulated, not delivered"), WhatsApp 24-hour rule, approvals and the two-person rule, audit trail.
- Accessibility basics: contrast passes everywhere in the last audit, skip link, focus handling, keyboard-reachable controls.
- Backend contracts: none of them need to change.

## 5. Baseline measurements (before this redesign, branch `audit/independent-rc`)

0 pages with sideways scroll on phones, 0 contrast failures (axe colour-contrast rule), about 4 undersized touch targets per size. These must not get worse.

## 6. Not yet known

Real device behaviour (iPhone Safari, on-screen keyboard), Lighthouse performance scores, screen-reader walkthroughs. These are planned for Phases 11 to 13 and are not claimed here.
