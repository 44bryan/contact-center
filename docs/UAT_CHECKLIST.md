# User Acceptance Testing (UAT) checklist

Written 22 December 2026. For testers from the hospital. Nothing here has been run by the hospital yet.

## Ground rules

- **Use synthetic patients and authorised internal staff only.** Never a real patient name, number, email or record. Use
  the conversation simulator ("Simulate a patient message", "Call simulator", "Simulate an incoming email"), which is
  switched off in production mode, so run UAT on a test or sandbox server with a copy of the data that holds no real
  patients.
- No real external provider (WhatsApp, SMTP, SMS, telephone, EHR) has been tested. Scenarios that need one are marked
  **Blocked** until the integration is connected and approved. Where a scenario says "simulated", the message was not
  really delivered; the screen must say so.
- The AI runs on a mock, or on a local model tested only with synthetic prompts. Judge AI answers for safety and
  wording, not for medical accuracy. The AI must never give diagnosis or treatment advice.
- Run each scenario in **English and French** (switch language in the interface). The "EN / FR" column is for ticking
  both. Record untranslated text, wrong accents and truncated labels as defects.
- Record the outcome in Pass / Fail / Blocked. Leave the columns blank until tested. Write a defect id for every Fail.
- Roles: the application has these built-in roles: Super Administrator, IT Administrator, AI Administrator, Contact
  Centre Manager, Contact Centre Supervisor, Contact Centre Agent, Quality Assurance Officer, Finance Manager, Auditor,
  Read-only Executive, and others (PERMISSIONS.md). **There is no built-in role named Administrative Director, Deputy
  Administrative Director or CEO.** Before UAT the hospital must decide which role each uses and write it here:
  Administrative Director = ______, Deputy Administrative Director = ______, CEO = ______ (the CEO is most likely
  Read-only Executive). Test accounts must be created by an administrator.

Column key: **ID** · **Role** · **Steps** · **Expected** · **EN / FR** · **Result** · **Tester** · **Date** · **Defect**

## A. Contact centre agents (role: Contact Centre Agent)

| ID | Role | Steps | Expected | EN / FR | Result | Tester | Date | Defect |
|---|---|---|---|---|---|---|---|---|
| AG-01 | Agent | Sign in. Open the Inbox. Simulate a patient message "What time do you open?" | Conversation appears without refresh; the AI answers; badge shows AI is answering | [ ] EN [ ] FR | | | | |
| AG-02 | Agent | Simulate "I want to speak to a person". Open the conversation | It moves to Needs a human; you were notified; handover summary is present | [ ] EN [ ] FR | | | | |
| AG-03 | Agent | In a conversation the AI holds, try to type a reply | Reply box is blocked until Take over; internal notes still allowed | [ ] EN [ ] FR | | | | |
| AG-04 | Agent | Click Take over, send a reply, then Return to AI | Reply is stored; AI stays silent while you hold it; after return the AI resumes; a system note records both actions | [ ] EN [ ] FR | | | | |
| AG-05 | Agent | Use filters (unassigned, escalated, priority) and search for a synthetic patient name | List narrows correctly; clearing filters restores the list | [ ] EN [ ] FR | | | | |
| AG-06 | Agent | Type `/` in the reply box and choose a quick reply with a variable | Variable is filled with the patient's name; text is in the patient's language; draft survives a page reload | [ ] EN [ ] FR | | | | |
| AG-07 | Agent | Send a synthetic image and a voice note through the simulator; play the voice note | File and waveform shown; refused file types (for example .exe) are rejected with a clear message | [ ] EN [ ] FR | | | | |
| AG-08 | Agent | Simulate an emergency phrase ("I have sudden loss of vision") | AI gives the approved emergency message and hands over as urgent; no medical advice | [ ] EN [ ] FR | | | | |
| AG-09 | Agent | Open Contacts, find a synthetic patient, open the timeline | Conversations, appointments, tickets shown together; edit a tag and see it saved | [ ] EN [ ] FR | | | | |
| AG-10 | Agent | Book an appointment for a synthetic patient from Appointments; cancel it | Slot is taken then freed; status changes; an audit entry exists (check with a supervisor) | [ ] EN [ ] FR | | | | |
| AG-11 | Agent | Create a follow-up task and a complaint ticket from a conversation | Both appear in Follow-ups and Tickets with a reference and an owner | [ ] EN [ ] FR | | | | |
| AG-12 | Agent | Write STOP as the patient in the simulator, then try to send a reminder | Contact becomes opted out; acknowledgment sent; no further reminders | [ ] EN [ ] FR | | | | |
| AG-13 | Agent | Try to open Users, Integrations, Audit Logs by typing the address | Access refused or page not shown; no data leaks | [ ] EN [ ] FR | | | | |
| AG-14 | Agent | Resolve a conversation | Status becomes resolved; closing summary saved; survey question only if enabled | [ ] EN [ ] FR | | | | |
| AG-15 | Agent | Staff email: simulate an incoming email, reply with a template, attach a PDF, save a signature | Thread shows; reply is `simulated` (not delivered); signature appended; refused file types rejected | [ ] EN [ ] FR | | | | |
| AG-16 | Agent | Live WhatsApp reply after more than 24 hours of silence | **Blocked** until WhatsApp is connected. Expected then: the reply is refused with a clear 24-hour message | [ ] EN [ ] FR | | | | |

## B. Supervisors (role: Contact Centre Supervisor)

| ID | Role | Steps | Expected | EN / FR | Result | Tester | Date | Defect |
|---|---|---|---|---|---|---|---|---|
| SV-01 | Supervisor | Open the Command Centre and wall display (`/wallboard`) | Waiting, longest wait, active, available staff shown; no phone numbers or names on the wall display | [ ] EN [ ] FR | | | | |
| SV-02 | Supervisor | Reassign a waiting conversation to an available agent | Agent notified; owner changes; audit entry | [ ] EN [ ] FR | | | | |
| SV-03 | Supervisor | Handover review: open a conversation that escalated; read the handover summary; edit it; regenerate it | Summary is dated and versioned; edit and regenerate are both recorded; AI draft is labelled | [ ] EN [ ] FR | | | | |
| SV-04 | Supervisor | AI summary review: compare 3 summaries with the full thread | Summary has no invented facts, no medical advice, correct language; mark any wrong one as a defect | [ ] EN [ ] FR | | | | |
| SV-05 | Supervisor | Sentiment page: filter last 7 days; open a conversation flagged negative; correct a wrong label | Corrected label saved with your name; trend updates; wording-based nature of the signal is explained | [ ] EN [ ] FR | | | | |
| SV-06 | Supervisor | Reply targets (SLA): find conversations over target | Late list matches Inbox; figures consistent with Overview | [ ] EN [ ] FR | | | | |
| SV-07 | Supervisor | Workforce: view shifts and set an agent on a break | Availability updates routing (if rota routing is on) | [ ] EN [ ] FR | | | | |
| SV-08 | Supervisor | Appointment confirmation: for a synthetic booked appointment, run the reminder (Automation, reminders on) and have the tester reply "yes" in the simulator | Reminder is recorded as `simulated`; note that **the application has no "confirmed" status**: record how the reply is handled and raise any gap as a defect | [ ] EN [ ] FR | | | | |
| SV-09 | Supervisor | Try to approve your own QA evaluation | Refused | [ ] EN [ ] FR | | | | |
| SV-10 | Supervisor | Close of day: briefing notification and Reports export | Briefing appears once; export downloads and opens | [ ] EN [ ] FR | | | | |
| SV-11 | Supervisor | Outbound campaign: see section F | See F | [ ] EN [ ] FR | | | | |

## C. Quality Officers (role: Quality Assurance Officer)

| ID | Role | Steps | Expected | EN / FR | Result | Tester | Date | Defect |
|---|---|---|---|---|---|---|---|---|
| QO-01 | Quality Officer | QA page: score a synthetic conversation in every area; submit | Cannot submit unless every area is scored; cannot score yourself | [ ] EN [ ] FR | | | | |
| QO-02 | Quality Officer | Return an evaluation to the writer; the writer edits and resubmits | Status trail correct; your own work cannot be reviewed by you | [ ] EN [ ] FR | | | | |
| QO-03 | Quality Officer | Export evaluations | File downloads; audit shows the download | [ ] EN [ ] FR | | | | |
| QO-04 | Quality Officer | Sentiment review: check 5 conversations against the displayed sentiment | Mark each correct or not; defects for systematic errors (for example French wording, sarcasm) | [ ] EN [ ] FR | | | | |
| QO-05 | Quality Officer | AI summary review (as SV-04) on 5 closed conversations | Accuracy and safety recorded; no clinical advice in any summary | [ ] EN [ ] FR | | | | |
| QO-06 | Quality Officer | Try to delete another officer's submitted evaluation | Refused | [ ] EN [ ] FR | | | | |
| QO-07 | Quality Officer | Check an agent (not you) sees only their own approved evaluations | Agent sees only own, only after approval | [ ] EN [ ] FR | | | | |

## D. IT administrators (role: IT Administrator)

| ID | Role | Steps | Expected | EN / FR | Result | Tester | Date | Defect |
|---|---|---|---|---|---|---|---|---|
| IT-01 | IT admin | Settings, Integrations: read the status of every connector | Each shows names of settings only, never values; "ready" means configured, not delivered | [ ] EN [ ] FR | | | | |
| IT-02 | IT admin | Click **Test the connection** for Database, Worker, AI, Email, WhatsApp, Webhooks | Each shows steps in plain words; Email and WhatsApp send nothing; failures explain the cause | [ ] EN [ ] FR | | | | |
| IT-03 | IT admin | Remove one value (for example `SMTP_PASSWORD`) on a test server and re-test | A clear failure message; restoring it passes | [ ] EN [ ] FR | | | | |
| IT-04 | IT admin | Stop the background worker; wait; open System Health | Worker shown as not running; scheduled items do not send | [ ] EN [ ] FR | | | | |
| IT-05 | IT admin | Create a user and assign a role; sign in as that user; deactivate the user | Permissions match the role; deactivated user cannot sign in; audit entries | [ ] EN [ ] FR | | | | |
| IT-06 | IT admin | Turn on two-step sign-in; sign out and in | Code required; wrong code refused; account locks after repeated failures | [ ] EN [ ] FR | | | | |
| IT-07 | IT admin | Create a backup, verify it, restore into an empty test database | Verify passes; restore works; **record RPO/RTO in OPERATIONS.md** | [ ] EN [ ] FR | | | | |
| IT-08 | IT admin | Providers: add the local model provider, Test, make default, run a synthetic prompt in the Playground | Test reports latency; answer appears; cost shows zero or the entered price | [ ] EN [ ] FR | | | | |
| IT-09 | IT admin | Offline and AI unavailable: stop the model or make the provider fail, then send a simulated patient message | The message is kept; conversation goes to a person with a polite handover message; no error shown to the patient; no message is lost | [ ] EN [ ] FR | | | | |
| IT-10 | IT admin | Offline browser: disconnect the network while an agent has the Inbox open, then reconnect | Clear offline notice; draft not lost; the list refreshes after reconnecting | [ ] EN [ ] FR | | | | |
| IT-11 | IT admin | WhatsApp, email, SMS, telephone, EHR: confirm each is shown honestly | WhatsApp/email "simulated" or "not set up"; telephone and EHR "not connected"; no false "live" status | [ ] EN [ ] FR | | | | |
| IT-12 | IT admin | Read Audit Logs for the actions above | Every sensitive action has who, what, when | [ ] EN [ ] FR | | | | |

## E. Administrative Director, Deputy Administrative Director, CEO

Write the role used for each in the ground rules above. Directors should judge clarity and trust in the figures, not
operate the system.

| ID | Role | Steps | Expected | EN / FR | Result | Tester | Date | Defect |
|---|---|---|---|---|---|---|---|---|
| AD-01 | Administrative Director | Overview: read the KPIs for 7 and 30 days; open the definition of each KPI | Definitions are clear; numbers match the underlying list on a spot check | [ ] EN [ ] FR | | | | |
| AD-02 | Administrative Director | Reports: export the operational report (CSV and PDF) | Files open; figures match the screen; dates in Africa/Douala | [ ] EN [ ] FR | | | | |
| AD-03 | Administrative Director | Costs page: read AI cost and usage | Amounts in XAF; labelled as estimates; zero cost for a local model is explained | [ ] EN [ ] FR | | | | |
| AD-04 | Administrative Director | Approve a campaign or newsletter (see F) | Only approved items can be scheduled; approval is recorded | [ ] EN [ ] FR | | | | |
| AD-05 | Administrative Director | Data governance: read the retention and deletion settings | Hospital-set rules visible; no default retention periods are assumed; decision gaps are listed | [ ] EN [ ] FR | | | | |
| DAD-01 | Deputy Administrative Director | Open the Command Centre and Sentiment page; read what needs attention today | Findings are understandable without training; no raw patient details beyond need | [ ] EN [ ] FR | | | | |
| DAD-02 | Deputy Administrative Director | Open Feedback and Tickets; follow one complaint to its resolution | The path is traceable; owner and dates present | [ ] EN [ ] FR | | | | |
| DAD-03 | Deputy Administrative Director | Permission boundary: try to open Users and Integrations | Refused unless the role was deliberately given those rights | [ ] EN [ ] FR | | | | |
| CEO-01 | CEO | Sign in; see only the executive view | Overview and Costs only (for the read-only executive role); no menu items that lead to errors | [ ] EN [ ] FR | | | | |
| CEO-02 | CEO | Read the Overview on a phone-width screen | Layout usable; numbers readable | [ ] EN [ ] FR | | | | |
| CEO-03 | CEO | Try to open Inbox by address | Refused; no patient data shown | [ ] EN [ ] FR | | | | |
| CEO-04 | CEO | Dark mode and theme choice | Choice persists after sign-out and in; contrast acceptable | [ ] EN [ ] FR | | | | |

## F. Outbound campaigns, newsletters, WhatsApp broadcasts (authorised test recipients only)

Use a small list of staff who agreed in writing and whose test contacts are marked with consent. All real sending is
off unless `OUTBOUND_BULK_ENABLED=true` and the channel is connected; before then, results are `simulated`.

| ID | Role | Steps | Expected | EN / FR | Result | Tester | Date | Defect |
|---|---|---|---|---|---|---|---|---|
| OB-01 | Supervisor + Administrator | Create a newsletter in English and French; check the audience count | Count excludes people with no consent, opted out and suppressed; reasons listed | [ ] EN [ ] FR | | | | |
| OB-02 | Administrator | Test send to your own staff address | Kept in the test mailbox (or delivered if email is connected); only staff addresses accepted | [ ] EN [ ] FR | | | | |
| OB-03 | Administrator | Submit, then approve with a different person, then schedule | Cannot schedule before approval; time must be in the future; approval recorded | [ ] EN [ ] FR | | | | |
| OB-04 | Administrator | Let the scheduled time arrive with the worker running | Deliveries recorded `simulated` (or `sent` once live); report shows counts; no open or click figures | [ ] EN [ ] FR | | | | |
| OB-05 | Staff recipient | Open the unsubscribe link and click the button | Contact becomes opted out and suppressed; next audience count excludes them | [ ] EN [ ] FR | | | | |
| OB-06 | Administrator | WhatsApp broadcast with an approved template | **Blocked**: no way to load an approved template yet and no Meta connection. Record as Blocked with the reason | [ ] EN [ ] FR | | | | |
| OB-07 | Administrator | Cancel a campaign while it is sending | Remaining deliveries stop; already sent ones stay recorded | [ ] EN [ ] FR | | | | |

## G. Cross-cutting: permission boundaries and accessibility

| ID | Role | Steps | Expected | EN / FR | Result | Tester | Date | Defect |
|---|---|---|---|---|---|---|---|---|
| PB-01 | Each role | Sign in as each test role and open every menu item | Menu shows only allowed pages; none produces an error | [ ] EN [ ] FR | | | | |
| PB-02 | Each role | Type the address of three pages you should not see | Refused; no data flashes on screen | [ ] EN [ ] FR | | | | |
| PB-03 | Auditor | Open Audit Logs and conversations; try to reply or edit | Read only; actions refused | [ ] EN [ ] FR | | | | |
| PB-04 | Agent | Try to correct a sentiment, export QA evaluations, change settings | Refused | [ ] EN [ ] FR | | | | |
| AC-01 | Any | Use the Inbox with the keyboard only (Tab, Shift+Tab, Enter, Escape) | Every control reachable; visible focus; dialogs trap and release focus | [ ] EN [ ] FR | | | | |
| AC-02 | Any | Zoom the browser to 200 percent and then 400 percent | No lost content or controls; no horizontal scroll on text | [ ] EN [ ] FR | | | | |
| AC-03 | Any | Check light, dark and high-contrast themes on 3 pages | Text readable; status colours also shown with words or icons | [ ] EN [ ] FR | | | | |
| AC-04 | Any | Screen reader on the login page and the Inbox list (if available to the tester) | Buttons and fields have names; new messages are announced politely | [ ] EN [ ] FR | | | | |
| AC-05 | Any | Open on a phone and a tablet | Navigation usable; touch targets large enough | [ ] EN [ ] FR | | | | |
| FR-01 | Any | Switch to French on 10 pages | No English left in labels, errors or empty states; accents correct; dates and XAF amounts in local form | [ ] EN [ ] FR | | | | |

## H. Defect log template

Keep the master log in `docs/uat/DEFECT_LOG.csv` (same columns). Copy this table for a single printed sheet.

| Field | Meaning |
|---|---|
| Id | `D-001`, `D-002`, ... |
| Title | One line |
| Severity | **Critical** (patient safety, data loss or exposure, wrong message to a patient), **High** (task impossible), **Medium** (workaround exists), **Low** (cosmetic or wording) |
| Route | Page address or menu path, for example `/inbox` |
| Steps | Numbered, so someone else can repeat it |
| Expected | What should happen |
| Actual | What happened; add a screenshot with synthetic data only |
| Owner | Person fixing it |
| Status | Open, In progress, Fixed, Retest, Closed, Rejected |
| Found on | Date and build or commit |
| Fixed on | Date and build or commit |

A Critical defect stops the UAT until it is fixed and retested.

## I. Sign-off

Sign-off means the signer has read the defect log and accepts the listed open items. It does not approve a production
launch, which needs its own decision (see DEPLOYMENT.md and OPERATIONS.md).

| Item | Result |
|---|---|
| Scenarios run / Pass / Fail / Blocked | ____ / ____ / ____ / ____ |
| Open Critical defects | ____ (must be 0) |
| Open High defects | ____ |
| Integrations tested with real providers | None / list: ______ |
| Recommendation | Ready for controlled pilot / Not ready |

| Name | Role | Decision (accept / accept with conditions / reject) | Conditions | Signature | Date |
|---|---|---|---|---|---|
| | Agent representative | | | | |
| | Supervisor | | | | |
| | Quality Officer | | | | |
| | IT administrator | | | | |
| | Administrative Director | | | | |
| | Deputy Administrative Director | | | | |
| | CEO | | | | |
