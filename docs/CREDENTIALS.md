# Obtaining and configuring credentials

Nothing here is needed for demo mode. Console layouts and names change — treat this as a
checklist and follow each vendor's current official documentation. Never paste a secret into the
database, the UI, a chat or Git: put it in `.env` (local) or a secret manager (deployed).

## 1. A model provider (pick one)

| Provider | What to obtain | Where it goes |
|---|---|---|
| **Amazon Bedrock** (proposed default) | AWS account; request access to a model in a region the hospital approves; an IAM role/user allowed to call `bedrock:InvokeModel`/Converse for that model only | Cloud Providers → kind `bedrock`, *Region*, *Model ID* (copy the exact ID from the Bedrock console). Credentials come from the standard AWS chain — prefer an IAM role over access keys |
| Anthropic API | API key from the Anthropic Console | `.env`: `ANTHROPIC_API_KEY=…`; provider kind `anthropic`, *Secret environment variable* `ANTHROPIC_API_KEY` |
| OpenAI API | API key | `OPENAI_API_KEY`; kind `openai` |
| Azure OpenAI | Resource endpoint, key, deployment name, API version | kind `azure_openai`; *Base URL* = endpoint; *Model ID* = deployment name; key env var. The `api_version` currently has to be set in the provider's `extra` field through the API |
| Google (Gemini / Vertex AI) | API key, or project + region with Vertex AI enabled | kind `google` |
| Local model (Ollama etc.) | A running OpenAI-compatible endpoint | kind `ollama`; *Base URL* e.g. `http://host:11434/v1`; no key |

Install only the SDK you need from `backend/requirements-providers.txt`. Then: **Add provider →
Test → Make default**. Enter the provider's real unit prices so cost estimates mean something.

## 2. WhatsApp Business (Cloud API)

You need, from the Meta developer / business tools:

1. A Meta Business portfolio (verified for production volumes) and a developer app with the WhatsApp product added.
2. A WhatsApp Business Account and a registered phone number → note the **Phone number ID**.
3. A **permanent access token** (system user) with WhatsApp messaging permissions.
4. The app's **App secret** (used to verify webhook signatures).
5. A **verify token**: any random string you choose.
6. The Graph API version shown in your app dashboard.

Configure `.env`:

```
WHATSAPP_VERIFY_TOKEN=<your random string>
WHATSAPP_APP_SECRET=<app secret>
WHATSAPP_ACCESS_TOKEN=<permanent token>
WHATSAPP_PHONE_NUMBER_ID=<id>
WHATSAPP_GRAPH_VERSION=<e.g. v2x.0 from your dashboard>
WHATSAPP_LIVE_ENABLED=false
```

In the Meta app, set the webhook callback URL to `https://<your-public-host>/webhooks/whatsapp`,
enter the same verify token, and subscribe to the `messages` field. Test with Meta's test number
while `WHATSAPP_LIVE_ENABLED=false` (inbound messages are processed; replies stay simulated).
Switch to `true` only after the checks in `docs/SECURITY.md`, with approved templates for any
message sent outside the 24-hour customer-service window and a working opt-out process.

## 3. SMS gateway

The adapter exists and sends one HTTP request for each message. Obtain from the provider: the sending address, a token, and an approved sender name.

```
SMS_API_URL=<address of the provider>
SMS_API_TOKEN=<token>
SMS_FIELD_TO=to          # name of the phone number field in the provider's documentation
SMS_FIELD_TEXT=text      # name of the text field
SMS_SENDER_ID=<approved name>
```

**These values switch real sending on as soon as `APP_MODE` is not `demo`.** Test with your own number first.

## 4. Email (SMTP)

```
SMTP_HOST=
SMTP_PORT=587            # STARTTLS
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=
```

The adapter can send, but nothing in the application uses it yet. Newsletters also need an email address field in the patient record, consent for email, and an unsubscribe link.

## 5. Issabel / Asterisk telephone system

Not built. Needed before work can start: the Issabel and Asterisk version, a test extension, how calls may be connected (ARI, AMI or a SIP trunk), network access from the server, and the rules for recording calls. See [VOICE.md](VOICE.md).

## 6. Website chat

Works now. Add the address of the website to `CORS_ORIGINS`, then copy the code from the Web Chat page.

## 7. Patient records (EHR)

Not built. Needed: the supplier's technical documents, a test system without real patients, and written permission to connect.

## Check the state

Administration → Integrations shows which settings are present. It never shows a value. "Ready" means that the settings are present, not that a real message was delivered.
