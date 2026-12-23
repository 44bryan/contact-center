# Hospital decisions and approvals checklist

Nothing below has been decided by the development team. Each line needs a named hospital owner and a date. Until it is ticked, the safe default in the right-hand column stays in force.

| # | Decision or approval | Needed before | Safe default now |
|---|---|---|---|
| 1 | **Who may approve bulk messages.** Proposed: Administrative Director and Deputy Administrative Director as approvers; Contact Centre Manager as reviewer. Confirm titles and people. Settings: Users and roles, "Who approves bulk messages" (Super Administrator only). | Any campaign, newsletter or broadcast | Super Administrator and the two proposed director roles; the author can never approve |
| 2 | Whether a separate review step is required, and whether reviewer and approver must differ | Pilot | Review required; reviewer and approver may be the same person |
| 3 | Which routine messages need no per-message approval (appointment reminders, satisfaction surveys). They are authorised once, as part of the automation settings | Real reminders | Reminders are simulated unless live sending is on |
| 4 | Authorisation to send **real messages** to patients (e-mail, WhatsApp, SMS), consent wording and the legal basis | Production | Off (`OUTBOUND_BULK_ENABLED=false`, `WHATSAPP_LIVE_ENABLED=false`) |
| 5 | Authorisation to send text to a **hosted AI provider**, or confirmation that only local models are used | Any hosted AI | Local model or mock only |
| 6 | Clinical approval of the emergency and clinical keyword lists (English and French), and the wording shown to patients | Pilot with real staff | Built-in defaults, flagged "pending clinical approval". See the benchmark: they miss some phrasings |
| 7 | Whether agents may see **all** conversations or only their department's (SEC-09) | Production | All agents see all |
| 8 | Retention periods and legal basis for conversations, recordings, audio and audit logs; deletion and export procedure | Production | Nothing is deleted automatically |
| 9 | Session lengths: access, inactivity (default 30 min), absolute (default 8 h) | Production | Defaults |
| 10 | Official name, logo files and exact **hospital blue** (hex) | Final theme | "MICEI Blue" theme is the default; the logo files in `frontend/public/brand` are working marks, not supplied artwork |
| 11 | Meta Business verification, WhatsApp number, template wording approval (hospital sign-off is recorded before a template is submitted) | WhatsApp | Templates stay local drafts |
| 12 | SMTP/IMAP mailbox and sending domain records (SPF, DKIM, DMARC) | E-mail | Not configured |
| 13 | SMS gateway contract | SMS | Not configured |
| 14 | PBX access and call recording consent policy | Telephony | Simulator only |
| 15 | EHR API specification, test environment, data-sharing agreement | EHR | Synthetic local connector |
| 16 | Production server, PostgreSQL hosting, TLS certificate, backup storage off the server, monitoring contact | Production | Not provisioned |
| 17 | Malware scanning product for uploaded files (SEC-06) | Production | Archive-size guard only |
| 18 | Pilot scope: named staff, test phones and mailboxes, duration, success criteria | Pilot | Pilot not started |
| 19 | Approval to deploy to production (separate from all of the above) | Production | Not authorised |

Record for each: owner, date, decision, and where it is documented.
