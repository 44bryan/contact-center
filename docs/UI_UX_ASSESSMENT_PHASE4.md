# Frontend design QA, Phase 4

## 1. Stitch designs: what exists and how reliable it is

The Stitch project holds **80 screens** (checked with `list_screens`). Observations:

- **15 titles appear more than once** (for example "Executive Overview", "Unified Inbox" and "P02 Unified Inbox", "P06 Contacts" and "P06 Contacts v2", and the "Page Content Only" pages P05, P20, P25, P30 to P33 and P36 twice). They are duplicates from retried generations. Keep one of each.
- **Coverage**: P01 to P38 map one-to-one onto implemented routes (Overview to My account, Sign in, two-step verification). F01 to F04 are proposals for e-mail, Newsletter Studio, campaign calendar and channel configuration. M03 to M06 and T01 to T04 are mobile and tablet variants. Two boards (design system, three logo concepts) are not screens to build.
- **Not in Stitch**: supervisor monitoring (the request timed out and no screen appeared), WhatsApp template management, approval history panels, session management, pilot banner. These were designed in code following the design system.
- **Reliability**: generation calls often time out and the screens appear later; edits can report success without persisting. Stitch was treated as a reference, not as a dependency. No further generation was attempted in this phase, and no real data was ever sent to it (synthetic prototypes only).

Not done: a pixel-level comparison of every one of the 80 screens against the implemented pages. The earlier phases compared the key screens (`STITCH_PHASE2.md`, `STITCH_PHASE3.md`); in this phase only the inventory above was refreshed.

## 2. Changes made

| Change | Why |
|---|---|
| Default theme is now **MICEI Blue** (the existing blue theme, renamed); "MICEI Signature" (teal) remains available. Eleven themes kept, none added | The hospital asked for blue. No supplied logo or exact brand blue exists in the repository; the logo files in `frontend/public/brand` are working marks, so the final hex and logo must come from the hospital (decisions checklist item 10) |
| Approval panel on campaigns, newsletters and broadcasts (who prepared, reviewed, approved; comment box; history; Send back) | Maker-checker |
| "Who approves bulk messages" panel in Users and roles | Configurable approvers |
| Pilot banner on every screen when pilot mode is on | Clear test environment |
| Newsletter progress bar corrected; campaign default channel changed from WhatsApp to e-mail; every broadcast sharing a template can now be reviewed | Found by the independent review |
| WhatsApp templates page and Inbox template sending, session list in My account | New modules (Phase 4 agents) |
| French strings added for every new label | EN/FR parity |

## 3. Known gaps

- Action buttons on the marketing pages are not yet hidden by permission (the server refuses them with a clear message). A campaigns-only user sees Edit and Cancel buttons they cannot use.
- The old "Update templates" button on the WhatsApp broadcast page calls a placeholder route; the real synchronisation is on the WhatsApp templates page.
- The browser regression drives the approval flow through the API for the second person; the second person's own screen (review and approve) was type-checked and covered by the final browser run only where stated in `PHASE4_REPORT.md`.
- Contrast and keyboard checks were repeated by the existing axe-based scripts; the new pages inherit the shared components.
