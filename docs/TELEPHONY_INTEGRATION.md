# Telephony integration: three different things

Written 22 December 2026. **Status: Blocked by external dependency** for everything that touches a real telephone
network. What exists today is a simulator (Implemented, Tested with simulated providers). No call, voice note or PBX
event from a real system has reached the application.

Three things are easily confused. They are separate projects with separate accounts.

| | (a) WhatsApp voice notes | (b) WhatsApp Business Calling | (c) Conventional phone calls through Issabel/Asterisk |
|---|---|---|---|
| What it is | Audio messages that a patient sends in a WhatsApp chat | Real-time voice calls over WhatsApp | Ordinary telephone calls on the hospital's number |
| Goes through | The WhatsApp Cloud API webhook (see WHATSAPP_SETUP.md) | A separate Meta calling feature on the Cloud API, with its own eligibility and approval | The hospital PBX and its telephone line (SIP trunk or hardware line) |
| In the code | Inbound download, storage, optional transcription | Nothing | Simulator and call records only |
| Status | Implemented, untested against Meta | Not built, not designed in detail | Not built; blocked on PBX access |

## Important: the hospital mobile number

The hospital's existing mobile number **does not automatically integrate into Issabel**. A mobile number belongs to a
mobile operator. To receive its calls in a PBX, the hospital needs one of: a SIM gateway (GSM gateway) connected to the
PBX, call forwarding to a number or DID that the PBX owns, or a number moved (ported) to a SIP provider. Likewise the
same number registered for WhatsApp Business is a WhatsApp matter, not a PBX matter. Whether one number can serve both the
WhatsApp mobile app and the Cloud API depends on Meta's current rules; check them first. Do not promise any of this to staff until the
PBX administrator and the operator have answered the questions in section 5.

## (a) WhatsApp voice notes

- Inbound voice notes are downloaded, stored and shown with a waveform and duration. Maximum 5 minutes and 12 MB.
- Transcription: only if `STT_API_URL` and `STT_API_KEY` are set (OpenAI-compatible endpoint, model `STT_MODEL`, default
  `whisper-1`). Without it the note is not read by the AI and the conversation goes to a person.
- The AI Tasks screen lists "Speech to text" and "Text to speech" tasks but marks them as not used by any feature; the
  transcription call reads the `STT_*` settings directly. Routing it through the task settings (local model, fallback,
  cost logging) is not done.
- A local speech model has not been tested. Only a local text model (Ollama, gemma4:12b) was tested, with synthetic
  text prompts.
- Accuracy for Cameroonian English and French on phone audio is unknown and must be tested with consented recordings.

## (b) WhatsApp Business Calling

Not built. If wanted later: check Meta's current eligibility, countries, pricing and approval for calling on the Cloud
API, and the audio path (WebRTC) it needs. It would be a new webhook event type and a media service, separate from the
PBX. Do not design it until the hospital decides it wants it.

## (c) Conventional calls through Issabel/Asterisk

### What exists
Verified in `backend/app/channels/voice.py` and `backend/app/api/routes/extras.py`:
- Speech interfaces and mock implementations (typed text stands in for speech), and a rewrite of replies for the ear.
- Keypad (DTMF) digits passed as input.
- A `call_records` table (phone, direction, status `in_progress|completed|transferred`, disposition, turns, start and end
  time, `is_simulated`) and a Calls page.
- **Calls, Call simulator**: start, say, hang up through the real AI pipeline. A call is "transferred" when the
  conversation is handed to a person. The simulator answers 403 in production mode.
- The Integrations screen shows telephony as not connected, and its test explains what to collect.

### What does not exist
Live media bridge, real speech recognition and synthesis, barge-in, queues, agent availability from the PBX, outbound
calls, call recording, callbacks, real transfers, missed-call capture, caller ID matching from a real call, post-call
summaries from real calls. (A conversation summary feature exists for chat conversations. Simulated calls create voice
conversations, but summaries for them have not been checked.)

### Adapter design (proposed, not built)
A separate small service, so a PBX failure cannot take down the application, talking to Issabel's Asterisk and to the
application's API.

| Concern | Design |
|---|---|
| Control interface | **ARI** (Asterisk REST Interface) if enabled, for call control and external media. **AMI** (Asterisk Manager Interface) for queue and agent status events and click-to-call. Choose after the Asterisk version and modules are known. AudioSocket or AGI only as fallbacks (see VOICE.md) |
| Events to receive | call started (caller number, dialed number), answered (by which extension or queue member), ended (hangup cause), missed or abandoned, queue entry and exit, transfer, DTMF |
| Records written | One `call_records` row per call with real timestamps, direction, disposition, duration, agent and queue; linked to the contact when the number matches; `is_simulated=false` |
| Queues and availability | Read queue members and pause status from Asterisk. Do not duplicate it: show it next to the application's own agent availability |
| Callbacks | A missed or abandoned call creates a follow-up task for a person to call back; the application never calls a patient back automatically without approval |
| Transfers | The PBX performs them (blind or attended) to an extension or queue; the adapter records the result |
| Recording | Off by default. Needs a documented legal basis, a spoken notice at the start of the call, retention period, access list and an audit trail, all approved by the hospital before any recording. Files stay on hospital storage. Consent for recording is separate from consent to be messaged |
| Transcription | Through the "speech to text" task once it is wired to the AI task settings, with a local model preferred so call audio stays inside the hospital. Quality must be measured on real phone audio |
| Post-call summary | Created from the transcript with the summarisation task, saved with the call, marked as AI draft, reviewed by the agent before it counts as the record |
| Failure rule | If the application, the internet or the speech service is unreachable, the call falls through to the existing human operator queue in the dialplan. This is a hard requirement |
| Safety | AI must not give clinical advice by voice, same rules as chat. Emergency wording needs clinical approval |

## 5. Information to collect from the PBX administrator

Hardware and line
- [ ] Issabel version; underlying Asterisk version (`asterisk -V`)
- [ ] Physical server or virtual machine, who administers it, is there a support contract
- [ ] How the hospital's numbers reach the PBX today: SIP trunk (provider name), PRI/analogue card, GSM gateway, or forwarding
- [ ] Every number to be answered (landlines, the mobile number): who owns it, how it is routed, can it be forwarded or ported
- [ ] Codecs on the trunk (G.711 a-law or u-law, others), number of simultaneous channels

Access and network
- [ ] Is ARI enabled? Output of `module show like ari` and `module show like audiosocket`
- [ ] Is AMI enabled? Which user and allowed addresses
- [ ] A test extension, a test queue and a test number, separate from live service
- [ ] Network path from the PBX to the application server (same LAN, VPN), firewall rules, ports
- [ ] Time zone and clock sync on the PBX (Africa/Douala)

Call handling
- [ ] Current IVR menu and opening hours; queue names, members, strategy and timeouts
- [ ] Which extensions are agents; how agents log in and pause
- [ ] Current voicemail and after-hours behaviour
- [ ] Existing recording: yes or no, where stored, notice given to callers, retention
- [ ] Reports the PBX already produces (call detail records)

Decisions for the hospital
- [ ] Is recording wanted? Legal basis, notice wording, retention, who may listen
- [ ] Is AI allowed to answer by voice at all, and for which numbers or hours
- [ ] Which speech service (local or external); data-processing approval for call audio
- [ ] Languages and accents to test; consent for test recordings
- [ ] Who in the hospital owns the telephone relationship with the operator or provider

## 6. Before any test on a real line

Use a test extension and a test number only. Do not forward the live hospital number. Rehearse the failure rule by
switching the application off during a test call and confirming a person answers.
