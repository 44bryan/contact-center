# External integration requirements (readiness, in activation order)

Honest status of every channel. "Code ready" means the adapter exists and is tested against a **mock**. It does **not** mean it has talked to the real provider. Nothing below is activated, and nothing may be activated without hospital authorisation.

| # | Integration | Code | Real provider verified | Blocking item (outside this repository) |
|---|---|---|---|---|
| 1 | E-mail (SMTP / IMAP) | Ready (modes: starttls, ssl, none for local only) | No | Mailbox, SMTP/IMAP host and credentials, SPF/DKIM/DMARC for the sending domain |
| 2 | AI models and retrieval | Ready (task routing, local model works, hosted adapters present) | Local model only (this laptop) | Hospital decision on hosted AI; model server sizing; approved knowledge content |
| 3 | WhatsApp (Meta Cloud API) | Ready (templates, window rule, webhooks, mock transport) | No | Meta business verification, WABA and phone number, public HTTPS URL, template approval by Meta |
| 4 | Speech to text | Adapter reads `STT_API_URL` (OpenAI-style) | No | Provider and credentials; French and English accuracy test on hospital-approved audio |
| 5 | Issabel / Asterisk telephony | Simulator and design only | No | PBX access, SIP or ARI details, network path, recording consent policy |
| 6 | SMS gateway | Generic HTTP adapter | No | Gateway contract (URL, auth, field names, sender id, delivery receipts) |
| 7 | EHR | Local synthetic connector only | No | EHR API specification and access (see `EHR_INTEGRATION_REQUIREMENTS.md`) |

For every integration, the same safe order applies: configure in a **test account**, run the connection test in Integrations (it never sends a real patient message), run the test procedure, review failure handling, then ask the hospital for activation. In **pilot mode** only the listed test recipients can receive anything.

---

## 1. E-mail

- **Account:** one mailbox for sending (SMTP) and one for receiving (IMAP, optional). Sending domain with SPF, DKIM and DMARC published, otherwise bulk mail will be filtered.
- **Configuration:** `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY` (`starttls`, `ssl`; `none` only to a local test server), `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`; for receiving `IMAP_HOST`, `IMAP_PORT`, `IMAP_USER`, `IMAP_PASSWORD`, `IMAP_ADDRESS`. Passwords live only in the server environment.
- **Permissions:** the mailbox user needs send and read; nothing else.
- **Network:** outbound TCP to the SMTP and IMAP ports from the backend and worker.
- **Webhooks:** none (IMAP is polled).
- **Connection test:** Integrations, E-mail, "Test connection" (logs in only; sends nothing).
- **Test procedure:** send a test newsletter to a pilot mailbox; confirm unsubscribe link, suppression list and bounce handling.
- **Failure handling:** failed sends are retried with back-off, then marked failed with the reason; failures are visible per campaign; sending pauses when the provider refuses.
- **Activation:** `OUTBOUND_BULK_ENABLED=true`, only after approval; approvals (two people) apply.
- Detail: `docs/EMAIL_SETUP.md`.

## 2. AI models and retrieval (RAG)

- **Account:** none for the local model. A hosted provider needs an API key **and the hospital's authorisation to send text off site** (the app redacts phones, e-mails and identity numbers first, but redaction is not a guarantee: see `SECURITY_ASSESSMENT.md` SEC-05).
- **Configuration:** Settings, AI providers, then Governance, AI tasks: choose a provider and model **per task** (chatbot, answers from documents, intent, sentiment, summaries, translation, speech). A fallback must be listed by an administrator; nothing falls back silently.
- **Hardware:** see `docs/AI_BENCHMARK.md`, section "Recommended configurations".
- **Network:** a local model server on the private network (for example the optional `ai` service in `docker-compose.prod.yml`).
- **Connection test:** Integrations, AI provider, "Test" (a tiny synthetic prompt).
- **Test procedure:** run `python -m tools.ai_benchmark.run --llm <model>` on the target hardware and compare with the table in the benchmark document; load the approved knowledge documents; review answers with the quality officer.
- **Failure handling:** per-task timeout, one retry, circuit breaker, then the conversation continues with staff.
- **Activation:** hospital approval; start with staff-only replies.

## 3. WhatsApp (Meta Cloud API)

- **Account:** Meta Business account (verified), WhatsApp Business Account (WABA), a phone number registered to it, a permanent system-user access token with `whatsapp_business_messaging` and `whatsapp_business_management`.
- **Configuration:** `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_WABA_ID`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`, `WHATSAPP_GRAPH_VERSION`; `WHATSAPP_LIVE_ENABLED=false` until approved.
- **Webhook:** `https://<public host>/webhooks/whatsapp` (HTTPS with a valid certificate, reachable from Meta). Signature is verified with the app secret.
- **Network:** outbound HTTPS to `graph.facebook.com`; inbound HTTPS from Meta.
- **Templates:** managed in WhatsApp templates (`docs/WHATSAPP_TEMPLATES.md`). Meta, not this software, approves them. Free-text messages outside 24 hours are refused by the server.
- **Test procedure:** use Meta's test number first; send a template to a pilot phone; reply and check the window; test a failed delivery and a duplicate webhook.
- **Failure handling:** temporary failures can be retried once by a person; webhook retries are de-duplicated.
- **Activation:** Meta business verification and template approval, hospital approval, `WHATSAPP_LIVE_ENABLED=true`.
- Detail: `docs/WHATSAPP_SETUP.md`.

## 4. Speech to text (and text to speech)

- **Account:** a transcription provider (OpenAI-compatible endpoint) or a local model server. French (including Cameroon accents) and English must be tested.
- **Configuration:** `STT_API_URL`, `STT_API_KEY`, `STT_MODEL`. (Per-task routing for speech is planned; today the adapter reads these variables.) Text to speech: not connected.
- **Test procedure:** hospital-approved, consented audio only; measure word error rate in both languages before any live use.
- **Failure handling:** a failed transcription leaves the call or voice note for staff; nothing is guessed.
- **Activation:** hospital approval and a retention rule for audio.

## 5. Issabel / Asterisk

- **Account:** access to the PBX (admin), a trunk, extensions, and an AMI or ARI user.
- **Configuration:** not yet implemented as an adapter; `docs/TELEPHONY_INTEGRATION.md` gives the design (ARI/AGI for call events, recording path, transfer rules).
- **Network:** the backend must reach the PBX control port on the private network; media never crosses the public internet unprotected.
- **Test procedure:** test extension only; the call simulator remains the only call source until then.
- **Activation:** hospital IT, recording-consent policy, PBX change window.

## 6. SMS

- **Account:** a gateway contract (URL, authentication, field names, sender id, delivery receipts).
- **Configuration:** `SMS_API_URL`, `SMS_API_TOKEN`, `SMS_FIELD_TO`, `SMS_FIELD_TEXT`, `SMS_SENDER_ID`.
- **Test procedure:** pilot phone only. Note: a defect that made bulk SMS call a method that did not exist was found and fixed in Phase 4 (`tests/test_pilot.py::test_sms_bulk_path_uses_a_real_method`); real delivery receipts are not mapped yet.
- **Activation:** gateway terms, sender-id registration, hospital approval.

## 7. EHR

See `docs/EHR_INTEGRATION_REQUIREMENTS.md`. Blocked until the hospital supplies the API specification, a test environment and a data-sharing agreement. The local connector uses synthetic data only. Never connect to production patient records without authorisation.
