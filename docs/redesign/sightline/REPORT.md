# MICEI Connect AI: implementation report

Date: 21 December 2026. Branch: `feature/sightline-frontend`. Recovery point: tag `baseline/pre-sightline`.
Not merged, not pushed, not deployed.

## Verdict

**Ready for your visual review. Not ready for hospital production.** See "Production readiness".

All testing used a copy of the database with synthetic records, a mock AI provider and simulated channels.

## What changed

- **Whole application, through shared parts:** design tokens, six themes with light, dark and system mode, sidebar, header, Logo B, favicon, buttons, tables, forms, dialogs, empty states, chart colours.
- **Structural work on specific pages:** Overview (trend against the previous period, channels over time, busy days), new Command Centre, new Appearance page, sign-in branding, Services (price button moved).
- **Other pages** keep their previous layout in the new design system. They were not individually recomposed, and they were not compared screen by screen with the Stitch references.

No backend, database, API, permission or workflow code changed.

## Route tracker

Every route passed the layout, axe and error sweep. "Flow" means a scripted task also passed on it.

| Route | Change | Flow |
|---|---|---|
| `/` Overview | New charts | CSV export |
| `/command` | **New page**, needs `conversations.view` | None |
| `/appearance` | **New page**, all users | Theme kept after reload |
| `/inbox` | Theme | Live messaging between two people |
| `/calls` | Theme | Simulated call |
| `/tickets` | Theme | Create, assign, resolve |
| `/notifications` | Theme | Open a linked alert (see Regression) |
| `/contacts` | Theme | Search, open record |
| `/appointments` | Theme | Add times, book, move, cancel |
| `/feedback` | Theme | None |
| `/referrals` | Theme | Create, move stage |
| `/outreach` | Theme | Create event, register |
| `/campaigns` | Theme | Create, approve, schedule |
| `/newsletters/email` | Theme | Create, preview, submit |
| `/newsletters/whatsapp` | Theme | Refusal message for template copy |
| `/webchat` | Theme | Copy code |
| `/ai/agents` | Theme | Edit, new version |
| `/knowledge` | Theme | Draft, review, search |
| `/automation` | Theme | Send, save |
| `/workflows` | Theme | Create, simulate |
| `/ai/playground` | Theme | Answer and emergency path |
| `/ai/providers` | Theme | Test demo provider |
| `/ai/governance` | Theme | AI off and on |
| `/reports` | Theme | CSV, XLSX, PDF |
| `/costs` | Theme | Budget, simulator |
| `/sentiment` | Theme | Analyse |
| `/workforce` | Theme | None |
| `/qa` | Theme | Score and review |
| `/bi-assistant` | Theme | Answers match the API |
| `/services` | Theme, price button moved | Add service and price |
| `/sla` | Theme | Create, delete |
| `/users` | Theme | Create, deactivate |
| `/integrations` | Theme | French text check |
| `/audit` | Theme | None |
| `/health` | Theme | None |
| `/backups` | Theme | Create and verify (test key) |
| `/settings` | Theme | Save, reject bad value |
| `/account` | Theme | Two-step sign-in |

Screenshots: `before/` and `after/`, each route at 1440 and 375 px. `after/` has two extra routes (`command`, `appearance`). The data in the two sets differs.

## Regression results

| Check | Result |
|---|---|
| Type check, production build | Pass. Build warns that the main chunk is 763 kB (221 kB compressed) |
| Backend tests | 168 passed |
| Task flows (`e2e/flows.mjs`) | 30 of 31 in the final run. `notifications` had no alert to open after I removed my test alert; it passed with one present |
| Role access (agent, supervisor, executive, auditor) | Pass |
| Live updates, sign-in, two-step, offline, server down | Pass |
| SLA and QA checks (`e2e/quality.mjs`) | 22 of 22 |
| Layout sweep: 38 routes at 1920, 1440, 1024, 768, 375, English and French | 228 views, 0 problems |
| 1280 and 320 px, horizontal overflow | None |
| Themes: 6 themes × light and dark × 12 pages | 144 views, 0 problems |

Flows depend on test data. Running `governance` and `playground` at the same moment can fail `playground`, because one switches AI off.

Test scripts edited: `flows.mjs` (two-button selector in Outreach, clearer QA failure, QA picks a conversation answered by another person).

## Accessibility

Target: WCAG 2.2 AA. This is **not** a conformance claim.

- **Checked automatically:** axe rules for WCAG 2.0, 2.1 and 2.2 A/AA, target size, clipped text, and non-text contrast of theme tokens. No violations on the views listed above.
- **Not checked:** keyboard-only walkthrough, screen readers, 200% and 400% zoom, dialogs and drawers in all six themes, review with real users.
- Automated tools find only part of the possible problems.

## Missing backend capabilities

| Capability | State | What is needed |
|---|---|---|
| Email mailbox (receive, thread) | Missing | Inbound mail connector, email channel on conversations, attachments |
| Email composer and sending | Partial: an SMTP sender class exists; Email shows as not connected | Configure SMTP, connect it to a send job, delivery and bounce tracking |
| Newsletter studio and sending | Partial: draft, approve, schedule; nothing sends | Send worker, unsubscribe and consent enforcement, visual editor |
| Campaign sending and calendar | Partial: draft to scheduled; nothing sends | Send worker, per-recipient status, calendar view |
| WhatsApp live and broadcasts | Partial: simulated | Meta business account, token, phone number ID, public HTTPS address, approved templates |
| Voice (Issabel) | Missing: call simulator only | PBX access and connector |
| Patient records (EHR) | Missing | API specification |
| Real AI provider | Not used so far | Provider key, then a test run |
| Agent availability for supervisors | Missing: the panel needs `users.manage`, so it is hidden from others | A small read-only availability endpoint |
| Conversations by department | Missing | Department routing on conversations (the Command Centre shows tickets by department) |
| Live channel health | Missing: shows configuration only | Connector health checks |

Nothing in the middle column "Missing" is presented as working in the interface.

## Communication roadmap

Order matters: each step depends on the one before.

1. **Outbound email:** SMTP setup, send job with retry, consent and unsubscribe.
2. **Newsletter and campaign sending:** recipient status and real delivery figures.
3. **Newsletter editor and campaign calendar.**
4. **WhatsApp live:** verification, templates, then broadcasts.
5. **Email inbox:** inbound connector and threading in the existing Inbox.
6. **Voice and EHR,** when access and specifications arrive.

Each step needs backend work and a separate approval.

## Production readiness

Blocking:

1. Your visual approval.
2. **Official hospital logo.** I did not find it in the project. Please send the file; the place for it is `HOSPITAL_LOGO` in `frontend/src/components/brand.tsx`.
3. Demonstration mode and demo credentials must be off, with real secrets set (including `BACKUP_KEY`).
4. MICEI clinicians must approve the emergency words; staff must replace example prices and documents.
5. A native speaker should review the French.
6. Manual accessibility testing.
7. A security review and a restore test on the target server.

Not blocking: main bundle size; charts look sparse with little data.
