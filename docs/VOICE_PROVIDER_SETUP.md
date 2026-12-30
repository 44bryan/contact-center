# Connecting a telephone provider

The provider answers the call and does the speech recognition and the speaking. Our server decides what to say, with the same
assistant, safety limits and hand-over rules as WhatsApp chat. Nothing else is installed.

**A real telephone number is needed to receive calls.** An alphanumeric sender name (for example "MICEI") only works for sending
text messages, never for calls. Check that the provider sells numbers for Cameroon, or forward a local number to an international one.

## Settings (Render, Environment; never in chat or in the code)
| Name | Value |
|---|---|
| `VOICE_PROVIDER` | `twilio` or `json` |
| `VOICE_SECRET` | Twilio: the account auth token. json: a long random secret shared with the provider |
| `VOICE_TRANSFER_NUMBER` | Optional. A number that rings a person when the caller needs one. Empty means the caller is promised a callback |
| `PUBLIC_BASE_URL` | The public https address of this site. The signature check uses it |
| `PILOT_MODE`, `PILOT_ALLOWED_PHONES` | While piloting, only the listed phones can use the line |

## Twilio
1. Buy or port a voice-capable number.
2. In the number's settings, "A call comes in": Webhook, `POST`, `https://YOUR-SITE/api/v1/voice/twilio`.
3. "Call status changes": the same address (this closes the call record when the caller hangs up).
4. Save, redeploy, call the number.

## Any other provider
Make the provider send a web request to `https://YOUR-SITE/api/v1/voice/json` for each thing the caller says, as JSON
`{"call_id","from","speech","digits","status"}`, with the header `X-Signature: <HMAC-SHA256 of the raw body, hex, key = VOICE_SECRET>`.
The answer is `{"say","language":"en|fr","action":"listen|hangup|transfer","transfer_to"}`: speak `say`, then do the action.
To add a provider with its own format, add a small class in `backend/app/channels/telephony.py` (verify, parse, render).

## What it does
Greets the caller (says it is an automated assistant), answers from the approved knowledge only, speaks French when the caller does,
repeats nothing twice if the provider retries, hangs up politely after silence or 14 turns, and hands over to a person when needed.

## Not verified
Tested with simulated provider requests only. No real call has been made. Speech quality, accents and Cameroon phone line behaviour
need a live test with the real number.
