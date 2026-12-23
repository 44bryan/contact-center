# Controlled pilot: set-up and onboarding guide

Status: **simulated verification only.** Pilot mode is tested with mock providers (`backend/tests/test_pilot.py`). Nothing in this guide has been run with a real patient, a real WhatsApp number or a real mailbox. It needs hospital authorisation before it starts.

## 1. What pilot mode is

A way to run the contact centre with staff and **synthetic records**, where the only real messages that can leave are to **test phones and test mailboxes you list**. It is switched on by the person who deploys, in the server's environment file, not from a screen, so a stolen administrator login cannot turn it off.

| Setting (`.env.production`) | Meaning |
|---|---|
| `PILOT_MODE=true` | Turns the limits on. |
| `PILOT_ALLOWED_PHONES=+2376…,+2376…` | Test phones for WhatsApp, SMS and one-time codes. |
| `PILOT_ALLOWED_EMAILS=a@x.org,b@x.org` | Test mailboxes. |
| `PILOT_BANNER=…` | The yellow bar shown on every screen. |

What it does, in plain words:

1. **Restricted outbound.** Every bulk message, reply and notification is checked twice: when the message is prepared (`outbound.transmit`) and again in the lowest layer that talks to WhatsApp, SMS or e-mail. Anyone not on the list is recorded as **simulated** (bulk) or **refused** (direct send). Nothing reaches them.
2. **Clearly marked test environment.** The banner appears on every screen for every signed-in person.
3. **Production campaigns disabled.** Bulk sending to the whole patient list cannot reach patients, because only the test list can receive anything. `OUTBOUND_BULK_ENABLED` and `WHATSAPP_LIVE_ENABLED` stay `false` until the hospital authorises real sending; with them off nothing is sent at all, even to the test list.
4. **No autonomous clinical answers.** The assistant never answers clinical questions: they are matched by the clinical screen and handed to staff. Emergency wording is handed to staff at once. Read the limits in `docs/AI_BENCHMARK.md` before relying on this: the keyword screen caught about half of unseen emergency phrasings in the held-out test. During a pilot, staff must watch the inbox, and the AI global switch (Governance, "AI enabled") should be set to the level the hospital agrees (for example staff-only replies).
5. **Audit.** Every action is recorded in the audit log (who, what, when). Approvals keep a full history.
6. **Feedback and defects.** Use the defect log below.

## 2. Before the pilot starts (IT administrator)

1. Deploy a **separate** pilot environment (not the production database). Use `docker-compose.prod.yml` and `.env.production.example` (see `docs/DEPLOYMENT_SPEC_FINAL.md`).
2. Set `APP_MODE=sandbox`, `PILOT_MODE=true`, the test lists and a banner. Leave `SEED_DEMO_DATA=true` so the data is synthetic.
3. Create accounts for the named pilot staff only. Everyone gets the least role that does their job.
4. Check the setup centre (Administration, Integrations). Every provider should say **not connected** or **connected to a test account**. Do not enter production credentials.
5. Confirm with the hospital, in writing: who may approve bulk messages (see `docs/HOSPITAL_DECISIONS_CHECKLIST.md`).
6. Take a backup, then run `deploy/check.sh`.

## 3. Onboarding by role

**Contact centre agent.** Sign in; the banner tells you this is a pilot. Open the Unified Inbox. Reply to the synthetic conversations. For WhatsApp, the window indicator shows if free text is allowed (24 hours after the patient's last message); outside it, choose an **approved template**. Use `/` for saved replies. Never type a real patient's details: the records are synthetic. Hand over with the summary button. Report anything odd with the defect form (section 5).

**Supervisor.** Use Live monitoring and the wall board. Take over or reassign conversations. Check the sentiment panel and the review queue. Review escalations (emergency and clinical) first each morning.

**Quality officer.** Score conversations in Quality; check that clinical and emergency messages were handed to staff; record any wrong automated answer as a defect with severity.

**IT administrator.** Own the environment file, backups, Integrations, sessions (My account shows active sessions; Users has "Sign out all sessions"). Do not change the approver roles without the hospital's decision.

**Approvers (for example Administrative Director, Deputy).** You receive bulk messages to review: open Campaigns, Newsletters or WhatsApp. You cannot approve what you wrote or submitted. If you change nothing, approve; if something is wrong, **Send back** with a comment. Editing after approval cancels the approval.

## 4. What to try (pilot script)

1. Sign in on two devices, sign out everywhere from one, confirm the other is signed out.
2. Create a campaign as one person, try to approve it as the same person (refused), approve as a second person, schedule it, watch it run: the result reads **Simulated** unless the recipient is on the test list.
3. Send an emergency-style message through the web chat: it must reach staff.
4. Ask a clinical question: the assistant must not answer it.
5. Open a WhatsApp conversation past 24 hours and send a template.
6. Create a ticket, appointment, and complete the reminder flow with a test phone.

## 5. Defect reporting

Record each problem in `docs/uat/DEFECT_LOG.csv` (id, date, reporter role, screen, what happened, what was expected, severity: blocker / major / minor, language). Severity rules: anything that sends to a non-listed recipient, shows another patient's data, or misses an emergency is a **blocker** and stops the pilot until fixed.

## 6. Ending the pilot

Export the audit log, the defect log and the feedback, take a final backup, then either set `PILOT_MODE=false` (only after the production approvals listed in the decisions checklist) or shut the pilot environment down.
