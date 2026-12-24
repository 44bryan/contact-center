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

# After the fixes (same audit, same 390 checks)
| Check | Before | After |
|---|---|---|
| Pages scrolling sideways (360 / 390 / 768 wide) | 2 / 2 / 2 (the open conversation, both themes) | 0 / 0 / 0 (768 fixed in a last small change, re-checked on its own) |
| Touch targets under 44 px, 360 / 390 wide | 364 / 364 | 4 / 4 |
| Touch targets under 44 px, 768 / 1024 wide | 4,776 / 4,856 | 942 / 1,020 |
| Contrast failures | 0 | 0 |
| "Clipped" text on phones | 10 | 10 (hidden table headers and tab rows that scroll on purpose, not visible defects) |

Full browser suite: 28 of 29 passed in the full run; `media.mjs` failed once because a random patient name contained the letters "stop" and matched the Stop button. It passes alone, and the test now matches the button exactly.

Screenshots: `docs/responsive-screens/` (before-/after- Inbox list, open conversation, Overview at 390 wide, light).

## Still open
- Filters sheet is built into the Inbox and the Overview only. Other pages with filter rows (Tickets, Contacts, Sentiment, Campaigns, Services and others) are not converted yet.
- About 940 small targets remain at tablet widths (mostly buttons inside tables and small links).
- Send button still sits under the text box on phones, not beside it.
- Real on-screen keyboard and real iPhone Safari were not tested.

# Second round (final numbers)
- Filters sheet now also on Sentiment, Reports, Knowledge, Audit Logs and Contacts (plus the Inbox and Overview from round one).
- Tablet (768 and 1024 wide): touch targets under 44 px went from about 1,000 to 4 per size; buttons, fields and the top-bar controls are 44 px high up to 1100 px wide. 0 pages scroll sideways; 0 contrast failures.
- Full browser suite on the final code: 29 of 29 scripts passed in one run.
- Still open: filter rows on pages not listed above (for example Tickets, Calls, Campaigns, Services) keep the old layout; Send button sits under the text box on phones; the audit ran only in Chrome's engine (no real iPhone Safari, no real on-screen keyboard); the full 5-size audit was not repeated after the last change (only 390, 768 and 1024 wide were).
