# WhatsApp Business Cloud API: setup and status

Written 22 December 2026 from the code on branch `feature/master-directive`. Meta's screens change often. Treat the
Meta steps as a checklist and follow Meta's current documentation for exact menu names.

**Do not message real patients during development.** Use a Meta test phone number and the few recipient numbers you
have added and verified yourself (staff phones, with their agreement). Keep `WHATSAPP_LIVE_ENABLED=false` until the
hospital approves a controlled pilot in writing.

## Status today

| Item | Status |
|---|---|
| Webhook, signature check, inbound parsing, status updates, 24-hour check, template sending, media download | Implemented, tested with simulated providers (stand-ins in the test suite) |
| Any call to Meta's real service | Not tested. No real WhatsApp credential has been used |
| Hospital number, business verification, approved templates | Blocked by external dependency (Meta, hospital) |
| Live patient messaging | Awaiting hospital approval |

## 1. Prerequisites

- A public HTTPS address for the webhook, with a certificate that browsers accept. Meta cannot call `localhost`. For
  development use a tunnel to your machine; for the pilot use the hospital server (see DEPLOYMENT.md).
- A Meta developer account and a Meta Business portfolio. Business verification is needed for production volumes and
  for the hospital's own number, not for the test number.
- A server that runs the application with `APP_MODE=sandbox` (not `demo`, which ignores live sending).

## 2. Create the app (Meta side)

1. In Meta for Developers, create an app of the business type and add the **WhatsApp** product.
2. Meta creates a **test business account and a test phone number**. Note the **Phone number ID** (this is not the
   phone number itself).
3. In the API setup page, add the **recipient numbers** you want to message. Meta asks each person to confirm by a
   code. Only these numbers can receive messages from the test number. Meta limits how many; check the current limit.
4. Note the **Graph API version** that your app dashboard shows (for example `v` followed by a number). The code has no
   default for it and refuses to build the sender without it.

## 3. Tokens and secrets

| Value | Where to get it | Server setting |
|---|---|---|
| Access token | The temporary token on the API setup page lasts about a day, enough for a first test. For anything longer create a **system user** in Business settings, give it the app and WhatsApp permissions, and generate a token that does not expire | `WHATSAPP_ACCESS_TOKEN` |
| Phone number ID | API setup page | `WHATSAPP_PHONE_NUMBER_ID` |
| App secret | App settings, Basic. The code uses it to check the `X-Hub-Signature-256` header on every webhook | `WHATSAPP_APP_SECRET` |
| Verify token | A random string you invent. It must match what you type into Meta | `WHATSAPP_VERIFY_TOKEN` |
| WhatsApp Business Account ID | Business settings, WhatsApp accounts (needed only for templates) | `WHATSAPP_WABA_ID` |
| Graph API version | App dashboard | `WHATSAPP_GRAPH_VERSION` |
| Live switch | Your decision | `WHATSAPP_LIVE_ENABLED` (default `false`) |

These are the only WhatsApp settings the code reads (`backend/app/core/config.py`). Put them in `.env` or
`.env.production`, never in the database, the screen, chat or Git. Without `WHATSAPP_APP_SECRET` the webhook answers
503. With a wrong one it answers 401 (this matches OPERATIONS.md).

## 4. Webhook

1. Callback URL: `https://<your-public-host>/webhooks/whatsapp`. The same path accepts `GET` (Meta's one-time
   verification, answered only when `hub.verify_token` equals `WHATSAPP_VERIFY_TOKEN`) and `POST` (events).
2. Verify token: the same string as `WHATSAPP_VERIFY_TOKEN`.
3. Subscribe to the **`messages`** field of the WhatsApp Business Account. Incoming messages and delivery/read/failed
   statuses both arrive under this field. No other field is read.
4. The proxy must pass the raw body unchanged, because the signature is computed over the exact bytes.
5. The endpoint answers quickly and processes the payload in the background, so Meta does not time out.

Check: Administration, Integrations, WhatsApp, **Test the connection**. It confirms the five values are set and asks
Meta for the display number, verified name and quality rating of your number. It sends no message. The Webhooks check
shows how many webhook calls were recorded in the last 7 days.

## 5. First controlled test (test number only)

1. Start with `WHATSAPP_LIVE_ENABLED=false`. Send a message from an authorised test phone to the test number. It should
   appear in the Inbox. Replies are recorded as `simulated`, nothing is sent back.
2. Set `WHATSAPP_LIVE_ENABLED=true`, restart, and send again. The AI or an agent reply should arrive on the test phone.
3. Note: the contact created from a real WhatsApp number is a normal (not synthetic) contact. Synthetic contacts and
   test conversations are never sent anywhere. Do not rely on that for real numbers.
4. Switch the flag back off when you finish.

## 6. Message templates

Meta only allows a business to start a conversation, or to write after 24 hours of silence, with a template that Meta
has approved.

- Create the template in **WhatsApp Manager** (Meta). Choose the category (utility for reminders and confirmations,
  marketing for promotions) and write one version per language (`en`, `fr`). Meta reviews it; approval can take time and
  can be refused.
- Templates are now managed in the application (Templates page): drafts, validation, submission to Meta, status sync,
  versions, availability warnings. See **WHATSAPP_TEMPLATES.md**. It needs `WHATSAPP_WABA_ID` (the WhatsApp Business
  Account ID, not the phone number ID) in addition to the token and Graph version. Not tried against Meta's real service.
  - The older `POST /whatsapp/templates/sync` placeholder in the campaigns code still answers "not available yet".
  - A broadcast still needs a template whose status is `APPROVED` (set only by a sync from Meta), otherwise it is
    skipped as "no content". Paused or disabled templates are therefore blocked.
- Reminders use the template named in Automation, `whatsapp_reminder_template` (lowercase letters, digits, underscore).
  The code sends it with language code `fr` or `en` according to the patient's language, and **no variables**. A
  template with placeholders in its body will be refused by Meta. Make the reminder template text fixed, or extend the
  code first.

## 7. The 24-hour service window

Verified in code (`channels/whatsapp.py`, `services/conversation.py`):

| Situation | What the code does |
|---|---|
| Live mode off | No window check. Everything is recorded as simulated |
| AI reply to a patient message | Sent as free text. It is always inside the window because it answers a message just received |
| Agent reply to a real contact, last patient message older than 24 hours (live or not live; demo and test conversations are exempt) | Refused with HTTP 409 and code `whatsapp_window_closed`. The Inbox then offers "Send an approved template" (guided flow, server-side checks, audited) |
| Reminders and ticket notices (`send_notification`) | Outside the window and live: sent only if a template name is configured, otherwise the result is `needs_template` and nothing is sent |
| Satisfaction survey after resolve | Sent only if inside the window (live mode) |
| Bulk broadcasts | Always sent as an approved template, never as free text |
| Staff sees the remaining window | Shown in the conversation header (open, closing soon, closed, time left) |

## 8. Opt-in and opt-out

- The patient writing `STOP`, `ARRET`, `ARRETER`, `UNSUBSCRIBE`, `DESABONNER` or `DESINSCRIRE` (exact word, accents and
  case ignored) sets the contact to opted out, immediately, whoever is in control, and an acknowledgment is sent.
  `START`, `SUBSCRIBE`, `REPRENDRE` or `REABONNER` opts in again.
- An opted-out contact receives no reminders, notices or broadcasts. Bulk sending also needs `opted_in`: contacts with
  no recorded consent (`unknown`) are excluded from broadcasts as "no consent".
- Consent is also editable per contact by staff. The wording of the consent request and where consent is collected
  (form, desk, first message) is a hospital decision. Not built: a first-contact consent message.

## 9. Delivery and read statuses

Status updates from Meta (`sent`, `delivered`, `read`, `failed`) are matched by the WhatsApp message id and stored on
the message (`delivery_status`) or on the broadcast delivery (`receipt`, counts). Repeated or out-of-order receipts are
tolerated, and a late "failed" does not undo a delivery already reported. Tested with simulated payloads only.

## 10. Media (images, documents, voice notes)

- Inbound: the webhook reads the media id, asks Meta for the temporary address, downloads the file (over HTTPS, at most
  12 MB of audio, 10 MB documents, 8 MB images), and stores it under `UPLOAD_DIR/media` named by a random id. The type is
  decided from the first bytes, never from the sender's declared type. Video and stickers are parsed but not accepted
  by the store, so they appear as "received, but the file could not be fetched" and go to a person.
- Voice notes are transcribed only if `STT_API_URL` and `STT_API_KEY` are both set (an OpenAI-compatible
  transcription endpoint). Otherwise the note is kept, not read by the AI, and the conversation goes to a person with
  reason `media_received`. A voice note is patient data: sending it to an outside service is a hospital decision.
  The AI Tasks setting "Speech to text" is listed but does not route this call today.
- Outbound: **staff cannot send files to a real WhatsApp patient.** In live mode the send control is withheld and the
  server answers 409. Files are accepted only as internal notes, or recorded as simulated when live mode is off.
  Uploading media to Meta is not built.
- Status: the download code is written to Meta's documented flow and tested against a stand-in only.

## 11. Duplicate prevention

Each inbound message id is written to `webhook_events` (unique per source and id) before processing. A repeat of the
same id returns "duplicate" and is ignored. Bulk deliveries are claimed row by row before sending, so two workers cannot
send the same one twice; a row left in "sending" after a crash is not retried automatically.

Known weakness found while reading: the message id is committed before the conversation is processed. If processing
then fails, the error is logged and Meta's later retry of the same id would be dropped as a duplicate, so that patient
message could be lost. The AI-failure path is protected (the message is kept and handed to a person), but a database
error is not. Treat this as a defect to fix before a pilot.

## 12. Failed delivery and recovery

- A failed single message is stored with `delivery_status=failed` and the error text. There is **no automatic retry**.
  For template messages the Inbox offers "Send again" once, only when the failure looks temporary (network, HTTP 5xx
  or 429). Free-text messages keep the older resend control.
- Bulk broadcast deliveries retry up to 3 times with growing delay (5, 10 minutes), then stay failed. Receipts
  from Meta can mark a delivery failed.
- Network failure on send is caught and recorded; it never loses the patient's inbound message.
- Inbound media that cannot be downloaded: logged, and the message is created as a placeholder for staff.

## 13. Handover to staff

The AI hands over for emergencies, clinical questions, a request for a person, low confidence, failed verification, an
AI error, a long conversation, the kill switch, or a file or voice note it cannot read. The conversation becomes
`awaiting_human`, routing assigns an owner, staff are notified, and a handover summary is saved. An agent takes over,
and the AI then stays silent until the agent returns the conversation. These parts are covered by simulated tests.

## 14. Go-live checklist

- [ ] Hospital approval in writing for a pilot; privacy review and consent wording approved
- [ ] Meta business verification, hospital number registered, display name approved
- [ ] Public HTTPS address, certificate renewal planned, webhook verified, `messages` subscribed
- [ ] Permanent system-user token stored in the secret store, not on a laptop
- [ ] Templates written, wording approved by the hospital, submitted from the Templates page, approved by Meta and synced (section 6; WHATSAPP_TEMPLATES.md)
- [ ] Fixed-wording reminder template tested on authorised numbers in English and French
- [ ] STOP and START tested from an authorised phone; opted-out contact receives nothing
- [ ] Inbound image, document and voice note tested; storage and access reviewed
- [ ] Duplicate and lost-message weakness (section 11) fixed and retested
- [ ] Agents trained on the 24-hour rule; a plan exists for replies after the window
- [ ] Kill switch drill done; monitoring of Integrations and System Health agreed
- [ ] `WHATSAPP_LIVE_ENABLED=true` set last, for the pilot group only

## 15. What the code does, what is untested, what is missing

| Area | Does today | Untested against Meta | Missing |
|---|---|---|---|
| Webhook verify and signature | Yes | Yes | |
| Inbound text, buttons, lists | Parsed and handled | Yes | |
| Inbound media | Downloaded and stored | Yes | Video, stickers; retry of failed downloads |
| Voice-note transcription | Optional outside service | Yes | Routing through the AI task settings |
| Send text | Yes | Yes | Interactive buttons and lists |
| Send template | Reminders, notices, broadcasts, Inbox (with variables) | Yes | Template variables for automated reminders |
| Template management | Drafts, validation, versions, submit, sync, availability warnings (WHATSAPP_TEMPLATES.md) | Yes | Media headers, authentication templates, scheduled sync |
| 24-hour rule | Enforced for agents, notices, survey; window shown to staff | Yes | |
| Opt-out and opt-in keywords | Yes | Yes | First-contact consent message |
| Delivery and read receipts | Stored, counted for broadcasts | Yes | |
| Duplicate prevention | By message id | Yes | Safe retry when processing fails |
| Failed single message | Recorded; template messages can be retried once when temporary | Yes | |
| Outbound media | Not sent to real patients | n/a | Upload to Meta |
| WhatsApp Business Calling, voice calls | Nothing | n/a | See TELEPHONY_INTEGRATION.md |
