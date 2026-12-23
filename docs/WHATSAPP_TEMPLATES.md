# WhatsApp message templates: administrator guide

Written 22 December 2026. Applies to the Templates page (Marketing, WhatsApp Templates) and to the Inbox template flow.

**Status of this work: code complete and tested against a stand-in for Meta. Nothing has been tried against Meta's real
service. No template is approved. Approval is Meta's decision and the application never assumes it.**

## 1. Why templates exist

WhatsApp lets staff write free text only within 24 hours of the patient's last message. Outside that window, or to start
a conversation, only a template that Meta has approved may be sent. The Inbox now shows the window (open, closing
soon, closed, with time left). When it is closed the text box is replaced by "Send an approved template".

## 2. Statuses

| Status shown | Meaning | Can it be sent to a patient? |
|---|---|---|
| Local draft | Exists only in this application. Never sent to Meta | No |
| Submitted, waiting for Meta | Sent to Meta for review (Meta also uses PENDING and IN_APPEAL) | No |
| Approved by Meta | Meta approved it at the last sync | Yes, if nothing flags it |
| Rejected by Meta | Meta refused it. The reason Meta gave is shown | No. Edit (new version), approve wording, submit again |
| Paused by Meta | Meta paused it (for example for quality). Flagged, warning sent to managers | No, blocked everywhere |
| Disabled by Meta | Meta disabled it. Any status word this application does not know is also treated as disabled | No |
| "Missing" flag | A submitted or approved template that Meta no longer lists | No |

Each saved edit of a draft is a new version row (history shown on the page). An approved, submitted, paused or
disabled template is never edited in place: use **New version**, which copies it into a new local draft named
`name_v2`, `name_v3` and so on. A rejected template can be edited; it goes back to local draft and keeps its history.

## 3. Day-to-day steps

1. **Create**: New template, or Create starter drafts (nine hospital templates in English and French, created as local
   drafts, never approved, never created automatically). The starter wording is a proposal.
2. **Check**: the editor validates live (name, language, length, variable numbering, examples).
3. **Hospital wording approval**: an administrator presses Approve wording after the hospital has approved the exact
   text. Any later edit removes this approval. Submission is refused without it.
4. **Submit to Meta** (administrators only). Without `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_WABA_ID` and
   `WHATSAPP_GRAPH_VERSION` the button is disabled, and a direct API call answers "not connected" and leaves the draft
   unchanged.
5. **Sync from Meta** (administrators only) reads every template from Meta, updates statuses and rejection reasons,
   imports templates that exist only at Meta, and marks templates Meta no longer lists. Running it twice changes
   nothing the second time. Run it after submitting, and on a schedule that IT agrees.
6. **Watch availability**: when Meta pauses or disables a template, or it goes missing, the Templates page shows a red
   banner, template managers receive an in-app notification, the Integrations card for WhatsApp lists it, and the
   template is blocked for the Inbox, for reminders that name it, and for broadcasts (a broadcast needs status APPROVED).

## 4. What the hospital must decide and approve

- The exact wording of every template in both languages (no clinical advice, no diagnosis or results, minimum patient
  data: first name, date and time, department, place).
- Category per template. Meta may reclassify a template; the category shown after a sync is Meta's. (Believed, not verified.)
- The consent wording and where opt-in is collected. The Inbox refuses a template unless the contact's consent is
  "Given". Opted-out contacts never receive anything.
- Who holds the "submit to Meta" right (default: Super Administrator and IT Administrator). Supervisors and Contact
  Centre Managers can write and edit drafts. Agents can only see templates and send approved ones.
- Which marketing templates may be used, and the opt-out wording. Marketing starter templates carry the footer
  "Reply STOP to unsubscribe"; STOP is handled by the existing opt-out code.

## 5. Sending from the Inbox

Selector (search, category, language; only approved templates, the patient's language first), variable form (suggested
from the contact and the next booked appointment, editable, validated), preview, eligibility check, confirmation, send.
The server repeats every check, so a direct API call cannot bypass them:

| Refused with code | When |
|---|---|
| `whatsapp_window_closed` | Free text to a real contact outside the 24 hours (note: also enforced when live sending is off, so training matches reality; demo and test conversations are exempt) |
| `not_in_control` | The sender is not the agent who holds the conversation |
| `no_consent` / `opted_out` | Consent not "Given", or the patient opted out |
| `phone_invalid` | No usable WhatsApp number |
| `template_not_approved` / `template_unavailable` | Not approved by Meta, or paused, disabled or missing |
| `language_mismatch` | Template language differs from the patient's language |
| `variable_missing` / `variable_too_long` | Variable values incomplete or too long |

Every send and every refusal is audited. A repeated idempotency key sends nothing a second time. In simulated mode
(live sending off, or demo or test conversations) the message is stored as "simulated, not delivered" and the screen
says so; it is never shown as delivered. Delivery states (sent, delivered, read, failed) come from Meta's webhook.
A failed message shows the reason. "Send again" appears only when the failure looks temporary (network error, HTTP 5xx
or 429), only once, and only when someone presses it. Nothing is ever resent silently.

## 6. Testing safely

1. Use Meta's test phone number and a few authorised recipient numbers that you added and verified (staff phones with
   their agreement). Never real patients.
2. Keep `WHATSAPP_LIVE_ENABLED=false` first: create, validate, submit and sync templates. Submitting a template is not
   patient messaging.
3. Create the test contact with the authorised number and record consent "Given".
4. Only after the hospital's written approval, set live sending to true for the pilot group.
5. A new template needs Meta's approval before it can be used with the test number as well.

## 7. Meta facts used, and what is not verified

Used as documented by Meta and known to the team: `POST` and `GET /{WABA_ID}/message_templates`; categories
AUTHENTICATION, MARKETING, UTILITY; statuses APPROVED, PENDING, REJECTED, PAUSED, DISABLED, IN_APPEAL; `rejected_reason`;
components HEADER, BODY, FOOTER, BUTTONS; variables `{{1}}`; example values required for variables; buttons QUICK_REPLY,
URL, PHONE_NUMBER; limits body 1024, header text 60, footer 60, button text 25; sending as `type: "template"` with
body `parameters`.

Not verified against Meta, so kept as constants in `backend/app/services/whatsapp_templates.py`:

- Template name length limit (512 here), the total and per-type button limits (10 here), the allowed language list
  (`en`, `fr`, `en_US`, `fr_FR` only because the hospital needs these).
- Whether a body that starts or ends with a variable is refused (shown as a warning only).
- Whether a rejected template may be resubmitted under the same name and language. If Meta refuses, use New version.
- The rule on new lines, tabs and runs of spaces inside variable values (values are cleaned defensively), and the
  200-character limit on one value, which is this application's own limit and not Meta's.
- How Meta treats a satisfaction survey (Marketing is used, the conservative choice).
- Unknown Meta statuses are treated as unavailable.

## 8. Known gaps

- AUTHENTICATION (one-time code) templates; media headers (image, video, document); header variables; URL buttons with
  a variable; named variables (only positional `{{1}}` is used); carousel, flows, catalogue and limited-time offers.
- Reminders sent by the automation (`whatsapp_reminder_template`) still send no variables; use fixed text, or extend
  the code. They are now blocked if the named template is known here and not usable.
- Staff cannot send files to WhatsApp (unchanged). Broadcast pages in Campaigns still use the older template list,
  which now carries the new status (`status` mirrors the new state).
- The old `POST /api/v1/whatsapp/templates/sync` placeholder in `campaigns.py` still exists and answers "not
  available"; use `POST /api/v1/whatsapp-templates/sync` (Templates page). It should be removed from `campaigns.py`.
- No scheduled sync. Statuses change only when an administrator presses Sync.

## 9. Permissions

| Permission | Granted to | Allows |
|---|---|---|
| `whatsapp_templates.view` | Agents, supervisors, managers, IT, auditors | See templates and statuses |
| `whatsapp_templates.manage` | Supervisors, Contact Centre Managers, IT, Super Administrator | Create, edit, preview, delete drafts, new versions, create starter drafts |
| `whatsapp_templates.submit` | IT Administrator, Super Administrator | Approve wording, submit to Meta, sync |
| `conversations.reply` | Agents and above | Send an approved template to a patient they hold |
