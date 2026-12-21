# Voice contact centre — what exists and what is needed

## Built (v0.2.0)
- `SpeechToText` / `TextToSpeech` interfaces and mock implementations (`backend/app/channels/voice.py`).
- `to_speech()` — rewrites chat replies for the ear (numbered options, no symbols, no year in dates).
- Keypad (DTMF) input mapped to the same flows (menu choices, one-time codes).
- Call records, simulated transfer to the human queue on any escalation, call history.
- **Live Calls → Call simulator**: typed text stands in for speech, through the real orchestrator.

## Not built — blocked on site information
The live media bridge between Issabel/Asterisk and the platform, real speech recognition/synthesis,
barge-in, call recording with consent, queues, outbound calls.

Before choosing the integration mechanism, collect on site:
1. Issabel version and the underlying **Asterisk version** (`asterisk -V`).
2. Whether ARI is enabled, and which modules are loaded (`module show like audiosocket`, `module show like ari`).
3. How calls reach the PBX today (SIP trunk provider, codecs — typically G.711 a-law).
4. Network path from the PBX to wherever the platform runs (same LAN, VPN).

| Option | Use when | Notes |
|---|---|---|
| ARI + External Media | ARI available and you want full call control (transfer, queues, DTMF events) | Audio as RTP to a media service you write; most flexible |
| AudioSocket | Module available; simplest raw audio stream over TCP | Less call control; transfers done in the dialplan |
| AGI / EAGI | Older Asterisk | Turn-based only, no real streaming or barge-in |

Design rule already enforced by the dialplan you will write: if the platform, the internet or the
speech service is unreachable, the call must fall through to the existing human operator queue.

Testing must include Cameroonian English and French accents and poor line quality with real recordings
(with consent) before any go-live; recognition quality on telephone audio cannot be assumed.
