# Stitch design tracker

Project: https://stitch.google.com/projects/6803300725859442158

Waiting for final approval. No frontend or backend code has been changed.

## Known limits of the designs

- Page screens show content only. The one shared sidebar and top bar is added at build time.
- The tablet screens draw their own slim icon rails, which differ from each other. The shell board is the reference.
- The canvas keeps older versions of edited screens. The review page shows the latest.
- Only the Clinical Teal light theme is drawn page by page. The other themes are defined in `themes.json`.
- The design system sheet shows some colours that differ from `themes.json`, and mentions offline drafts, which do not exist.
- There is no clickable prototype.
- Logo wordmarks are live text with the font embedded, not outlined paths.

## Routes (36 plus sign-in)

| Route | Page | Desktop | Phone or tablet design |
|---|---|---|---|
| `/` | Overview | P01 | m-overview |
| `/inbox` | Inbox | P02 | m-inbox, T01 |
| `/calls` | Calls | P03 | Build step 9 |
| `/tickets` | Tickets | P04 | Build step 9 |
| `/notifications` | Notifications | P05 | Build step 9 |
| `/contacts` | Contacts | P06 | Build step 9 |
| `/appointments` | Appointments | P07 | Build step 9 |
| `/feedback` | Feedback | P08 | Build step 9 |
| `/referrals` | Referrals | P09 | Build step 9 |
| `/outreach` | Outreach | P10 | Build step 9 |
| `/campaigns` | Campaigns | P11 | Build step 9 |
| `/newsletters/email` | Newsletters | P12 | M04, T03 |
| `/newsletters/whatsapp` | WhatsApp | P13 | Build step 9 |
| `/webchat` | Web Chat | P14 | Build step 9 |
| `/ai/agents` | AI Agents | P15 | Build step 9 |
| `/knowledge` | Knowledge Base | P16 | Build step 9 |
| `/automation` | Automation | P17 | Build step 9 |
| `/workflows` | Workflows | P18 | Build step 9 |
| `/ai/playground` | Playground | P19 | Build step 9 |
| `/ai/providers` | Providers | P20 | Build step 9 |
| `/ai/governance` | Governance | P21 | Build step 9 |
| `/reports` | Reports | P22 | M05, T02 |
| `/costs` | Costs | P23 | Build step 9 |
| `/sentiment` | Sentiment | P24 | Build step 9 |
| `/workforce` | Workforce | P25 | Build step 9 |
| `/qa` | QA | P26 | Build step 9 |
| `/bi-assistant` | BI Assistant | P27 | Build step 9 |
| `/services` | Services & Pricing | P28 | Build step 9 |
| `/sla` | SLA Policies | P29 | Build step 9 |
| `/users` | Users & Roles | P30 | M06, T04 |
| `/integrations` | Integrations | P31 | Build step 9 |
| `/audit` | Audit Logs | P32 | Build step 9 |
| `/health` | System Health | P33 | Build step 9 |
| `/backups` | Backups | P34 | Build step 9 |
| `/settings` | Settings | P35 | Build step 9 |
| `/account` | My Account | P36 | Build step 9 |
| `login` | Sign in | P37 | Build step 9 |
| `login` | Two-step verification and session states | P38 | Build step 9 |

## Proposed, needs backend work

- F01: Email mailbox
- F02: Newsletter studio
- F03: Campaign calendar and audiences
- F04: Channel configuration
- M03: Phone: email composer
