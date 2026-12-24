# Responsive audit (before any fix)

Run: `bash scripts/e2e.sh e2e/audit.mjs` (fresh test database, synthetic data only).
Coverage: 36 pages plus the open Inbox conversation, at 360x740, 390x844, 768x1024, 1024x768 and 1440x900, light and dark. 390 measured rows, 0 crashes.
Measured: sideways page scroll, clipped text, touch targets under 44 px, contrast (axe color-contrast). Screenshots were also read by eye.

## Measured results
| Check | Result |
|---|---|
| Page-level sideways scroll | Only the open Inbox conversation: +159 px at 360, +129 at 390, +75 at 768. No other page, no laptop size. |
| Contrast failures (axe) | 0 on every page, size and theme. Dark mode looks consistent. |
| Clipped text | 5 pages on phones (table headers on Tickets, Services, AI providers, Account, a Target column). |
| Touch targets under 44 px | Phone: 364 in total. Tablet/small laptop (768, 1024): about 4,800, mostly sidebar links (36 px high) and table sort buttons (24 px high) on every page. |

## Problems, most serious first
1. **Inbox conversation view on a phone** (what you described): the page scrolls sideways; there are two stacked headers (app bar and conversation header); name, status chips, WhatsApp-window chip and three buttons use about a third of the screen; chips are cut off ("Simulated…"); the reply box is tall and the whole screen feels small. No day separators, bubbles are not grouped by sender, and the look is not messenger-like.
2. **Filter rows on every list page** (Inbox list, Overview, others): every filter is a full-width box, stacked. On the Inbox list, search plus 5 filters and 3 checkboxes take about 40% of the phone screen before the first conversation appears. They need to collapse into a "Filters" sheet.
3. **Touch targets on tablet and small laptop** (768 to 1024 wide): sidebar links are 36 px high, table sort buttons 24 px high, small buttons 40 px. Hard to hit with a finger.
4. **Tables on phones**: they become cards, which works, but sort buttons are tiny and 5 pages clip a header. Rows with action buttons (Users) are tall and repetitive.
5. **Overview filters on a phone**: date fields and selects stack into a block of 5 full-width controls and push the numbers far down.
6. **Small buttons on phones** (Test, Test the connection, Sign out everywhere): 40 px high, below 44.

## Already fine
Dark and light themes pass contrast everywhere measured; bottom navigation works on phones; there is no sideways scroll on any page except the open conversation.

## Not tested yet
A real on-screen keyboard (the headless browser has none), real iOS Safari (only Chrome engine was run), and slow-network behaviour.
