# External connectors

Every connector is off until configured on the server. Put secrets in `.env.production` only. While off, the
application records what it would send as **simulated** or says the connector is not set up.

| Connector | What is built | Settings | Needed from others | Verified against the real service |
|---|---|---|---|---|
| Outgoing email (SMTP with STARTTLS) | Sending, attachments, retry, bounce reading | `SMTP_HOST/PORT/USER/PASSWORD/FROM`, `OUTBOUND_BULK_ENABLED` | Mail account; SPF, DKIM and DMARC for the domain | No |
| Incoming email (IMAP over TLS) | One inbox read every scheduler cycle | `IMAP_HOST/PORT/USER/PASSWORD/ADDRESS`; a mailbox with the same address in Email → Mailboxes | Mailbox account | No (adapter tested with a stand-in) |
| WhatsApp Cloud API | Webhook, replies, bulk templates | `WHATSAPP_*`, `WHATSAPP_LIVE_ENABLED` | Meta business verification, approved templates, public HTTPS | No |
| SMS gateway | Generic HTTP JSON adapter | `SMS_*` | A provider account | No |
| Web chat | Built in | `CORS_ORIGINS` must list the hospital website | Website access | Local only |
| Telephony (SIP / Issabel) | **Not connected.** Voice logic and call records only, see VOICE.md | — | Issabel access, SIP trunk, speech service decision | No |
| AI providers | Anthropic, OpenAI-compatible, Azure, Bedrock, Google, Ollama | Secret by name in Providers | Account, data-processing approval | No (mock in tests) |
| Records system (EHR) | Guarded interface and a mock | `EHR_CONNECTOR` | Supplier documentation, governance approval | No |

**Email: why IMAP first.** It works with most mail hosts and needs one account. If the hospital uses Microsoft 365,
Microsoft has retired password sign-in for IMAP there, so a Microsoft Graph connector (app registration with access
limited to the shared mailboxes) or OAuth for IMAP would be needed; neither is built. Confirm the mail host before
this work. The receiving code takes any source of raw messages, so a Graph source can be added without changing how
mail is filed.

**Public addresses.** WhatsApp: `https://<host>/webhooks/...` as listed in CREDENTIALS.md. Unsubscribe links use
`PUBLIC_BASE_URL`.
