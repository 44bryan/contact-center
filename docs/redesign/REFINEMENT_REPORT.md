# Second design refinement and validation phase (before Checkpoint 5)

Branch `feature/ui-reconstruction`, local only. Nothing pushed, merged or deployed. All screenshots are real browser renders of the dev app using synthetic demo data only.

## 1. What six independent reviewers found
Six reviewers were given the rendered screenshots, the approved prototypes and the code, told not to approve by default. Their reports are model output; each finding below was checked against the code or a screenshot before acting.

| Reviewer | Score they gave | Headline |
|---|---|---|
| Senior product designer | 4/10 | Foundations right, but inbox and dashboard are still partly restyled legacy layouts; header overload; flat hero chart |
| Typography | 6.5/10 | Sound tokens; no page-level title; 14px panel titles; label truncation in French; orphan sizes |
| Mobile UX | 5.5/10 | Structure right; chat header/composer too tall; keyboard handling absent |
| Contact-centre workflow | 4.5/10 | Restyle more than Concept B; escalation not in the stream; "took over" shown as an Internal note |
| Dashboard / dataviz | 6/10 | Sparse data drawn as a broken ramp; staff green vs WhatsApp green; KPI slots uneven |
| Accessibility / interaction | 5/10 | Hidden tab stops in collapsed rail, no drawer close button, popover/dialog behaviour, no chart tables beyond one |

## 2. Fixed in this phase (validated)
- **Patient-safety presentation (inbox):** system events ("X took over the conversation") are no longer drawn as an Internal note; they are centred event rows. Escalations are now recorded in the message stream with their time and persist after take-over (previously the banner vanished).
- **Dashboard:** a sparse series (3 or fewer active days) is shown as columns with a one-line explanation instead of a flat line with a cliff; the dashed "period before" line and key hide when there is no earlier data; the peak label flips left near the right edge; "Who handled" is now the composition list (no zero rows, no 3-hue donut); bar labels wrap onto a second line instead of being cut (incl. French); panel titles 16px; wait times no longer shout at headline size.
- **Mobile:** touch targets >= 44px at <= 1100px (tokens now keyed to width, not only phones); design-system page no longer wider than the screen (nested `.page` removed; tables scroll inside their panel); cut-off controls fixed; short-screen/landscape layout (header chips hidden, composer one compact row, bars hidden in thread); toast moved to the top on phones so it cannot cover the composer; `visualViewport` handler sets `--vvh` so the reply box follows the on-screen keyboard (needs a physical device to prove); `viewport-fit=cover` + safe-area insets; removed the `interactive-widget` key (Safari warns about it).
- **Accessibility:** collapsed-rail section headers no longer invisible tab stops; drawer has a visible Close button; notification dots reach 3:1; `main` focus ring; forced-colors states; `.sk` animation off for reduced motion; tiny chip targets >= 24px on desktop.
- **French:** "Other conversations" and the new strings are translated; queue tabs no longer clipped.
- **Colour:** channel palette replaced with a validated set (previous colours failed colour-blind and normal-vision separation).

## 3. Not fixed yet (reviewer findings accepted as valid, deferred)
These need design decisions or larger rebuilds; none was started so the foundation can be approved first.
1. Inbox is not yet full Concept B: no inline AI suggested-reply chips (suggestions stay behind a button on purpose: no automatic AI calls), no "new messages" divider, no WhatsApp-window countdown inside the composer, no template/AI-draft toolbar parity, context panel not yet the structured card layout (summary bullets, next-appointment tile, ticket card), no queue keyboard navigation (j/k), no "Unassigned/At risk" tabs, failed-message red bubble/supervisor retry not redesigned, draft marker in queue rows.
2. Phone conversation header still two rows (name row + actions row); Concept B has one 56px row with an overflow menu. Composer is three rows.
3. Dashboard: only one KPI has a sparkline (the backend has no daily series for the others and none is invented); no "compare" toggle; native date inputs show the browser's date format; staff/AI/wait semantic colours were not re-validated together with channel colours (the review's validator run says the combined set fails the normal-vision floor); heatmap needs month labels and a table view; only one chart has a "Show as table".
4. Accessibility: popover/dialog focus management (Filters, Saved/Suggested replies), focus handling on phone pane switches, Tabs `aria-controls`/tabpanel, combobox pattern for slash commands, `lang` on patient messages, toasts pause/dismiss.
5. Typography: dashboard and inbox have no page-level 22/28 title (the top bar carries a 16px title); orphan sizes 12.5/20/22/24/28 remain on non-foundation pages (Checkpoint 5); legacy `index.css` still carries typography that is correct only through load order.
6. Not tested: Lighthouse (not run), physical iOS/Android devices, screen readers (NVDA/JAWS/VoiceOver/TalkBack), forced-colors rendering, 400% zoom and text-spacing.

## 4. Inbox: genuine Concept B or restyle?
Honest verdict: **a substantive restyle with real structural changes, not yet a full Concept B workspace.** Real changes: avatar + channel badge, "Needs attention / Other" grouping, message grouping, bubble hierarchy (staff solid / AI tinted / note amber), composer as one card, summary-first context pane, and now in-stream events. Missing items are listed in 3.1. Side-by-side: `acceptance/compare/inbox-desktop.png`, `mobile-conversation.png`.

## 5. Prototype comparison (genuine improvement / technical constraint / incomplete)
| Area | Result |
|---|---|
| Concept B desktop inbox | Improvement: accessible contrast, honest simulated labels. Constraint: no AI chips auto-fetched; no SLA target data in seed. Incomplete: see 3.1 |
| Concept B mobile conversation | Incomplete: two-row header, tall composer |
| Concept A navigation | Improvement: labelled, collapsible, tooltips, emblem. Matches intent |
| Concept C dashboard | Improvement: KPI cells, period control, weekend shading, validated palette, composition lists. Constraint: no CSAT/SLA/agent metrics in backend. Incomplete: sparklines on other KPIs, compare toggle |

## 6. Testing (executed, with results)
- Browser suite: 29 scripts, **all pass**. In one full sequential run 7 failed on a timing flake (axe scanned while a toast was still fading in; "color-contrast: <span>Toast text</span>"); those 7 passed when rerun, so the flake is environmental under load, not a defect, but it is a real fragility in the tests.
- Mobile matrix (8 widths, portrait + landscape under 700px, dashboard / inbox list / conversation / design system): Chromium 56 views 0 problems; WebKit 56 views 0 problems. This is **emulation** (Playwright Chromium and WebKit with phone viewports and touch). It does not include the on-screen keyboard, iOS Safari toolbar, real touch accuracy, or system text size.
- `npm run build` OK; `tsc --noEmit` clean.
- Backend: 447 tests pass (3 needed `--basetemp` because the Windows temp folder `pytest-of-GROD` is access-denied for this user; unrelated to code). SQLite only; PostgreSQL was not re-run in this phase.
- Not run: Lighthouse, manual keyboard walk-through, screen readers. Axe reporting no violations is not WCAG conformance.

### Edited browser tests (assertions not weakened)
- `flows.mjs`: dark-theme toggle now reached through the account menu because the top-bar moon icon was removed deliberately (same assertion afterwards: dark class applied).
- `wall.mjs`: theme ids changed to the three new themes; **added** an assertion that a legacy saved theme (`ocean`) migrates to `micei`.
- `media.mjs`: queue filters moved into a Filters popover on desktop, so the test opens it first, then makes the same selections and assertions.
- `themes.mjs` now **fails** on accessibility problems (before it only printed them).

## 7. Screenshot management
`frontend/e2e/audit-before/` (29 MB, 390 PNG) was committed to history by `d41e270`. No history rewrite or force-push was done (not authorised). Going forward: generated review images (`e2e/ds`, `matrix`, `pack`, `audit`, `audit-before`, `matrix-*.json`) are git-ignored; the tracked audit folders are removed from the index only (files stay on disk; history unchanged). Curated acceptance screenshots live in `docs/redesign/acceptance/` (about 4 MB) and are regenerated with `bash scripts/e2e.sh e2e/pack.mjs`. All images are from synthetic demo data (names such as "Test Patient 2"); no real patient data is present. A history rewrite to reclaim the 29 MB would need your explicit approval and coordination with the other collaborator.

## 8. Try it on your phone (local network, synthetic data only)
1. Use a development database with demo data only (the default dev SQLite seeded by the app, not a copy of production).
2. Backend: `cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000` ; frontend: `cd frontend && npm run dev -- --host` (proxy to the backend is already configured).
3. Phone on the same Wi-Fi: open `http://<your PC's LAN IP>:5173` (find it with `ipconfig`). Allow the two ports through the Windows firewall for the private network only; remove the rules afterwards.
4. Log in with the demo account. Do not enter real patient data, do not connect WhatsApp or any provider.
5. Things worth trying: keyboard open in a conversation, landscape, text size, drawer, Filters sheet, dark mode, French.
6. Stop both servers when done.
