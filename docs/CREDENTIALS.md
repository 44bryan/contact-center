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

## 3. Not yet usable (adapters not built)

SMS provider, SMTP, Issabel/Asterisk SIP, EHR API. When these are implemented their settings will
follow the same rule: configuration in the UI, secrets by environment-variable name.
