# Email setup: SMTP, IMAP, newsletters

Written 22 December 2026 from the code on branch `feature/master-directive`. No real mail server has been used. Staff
email, newsletters and the incoming reader are **Implemented** and **Tested with simulated providers** (a stand-in
mail source and captured messages). Nothing is **Tested with real providers**. The hospital mail host and domain are an
**external dependency**.

## 1. Settings the code reads

| Setting | Default | Meaning |
|---|---|---|
| `SMTP_HOST`, `SMTP_PORT` | empty, 587 | Outgoing server |
| `SMTP_USER`, `SMTP_PASSWORD` | empty | Sign-in. If `SMTP_USER` is empty no sign-in is attempted |
| `SMTP_FROM` | empty | Sender address. Sending refuses to start without it and `SMTP_HOST` |
| `SMTP_SECURITY` | `starttls` | `starttls`, `ssl` (implicit TLS, usually port 465) or `none` |
| `IMAP_HOST`, `IMAP_PORT` | empty, 993 | Incoming server, implicit TLS only |
| `IMAP_USER`, `IMAP_PASSWORD` | empty | Sign-in |
| `IMAP_ADDRESS` | empty | Must equal the address of an active mailbox created in Email, Mailboxes |
| `OUTBOUND_BULK_ENABLED` | `false` | **Master switch for real sending of every email**, staff email included. Off means "simulated" |
| `PUBLIC_BASE_URL` | `http://localhost:8000` | Address patients can reach; used in unsubscribe links |

Real sending needs all of: `APP_MODE` not `demo`, `OUTBOUND_BULK_ENABLED=true`, SMTP host and sender set, and a
recipient that is not a synthetic contact. Otherwise the message is stored as `simulated` and nothing leaves the
server.

Rules for `SMTP_SECURITY=none`: allowed only when `SMTP_HOST` is `localhost`, `127.0.0.1` or `::1`. Any other host is
refused so a password never crosses a network in clear.

**Known inconsistency.** Staff email (Email page) and the connection test honour `SMTP_SECURITY`. Newsletters,
campaigns and the newsletter test-send use an older sender that always uses STARTTLS and ignores `SMTP_SECURITY`.
Port 465 or a plain local server works for staff email but fails for bulk email until that sender is changed.

**Known limit.** The IMAP reader and its connection test use implicit TLS only. A local test IMAP server must speak
TLS, or the test must use the built-in "Simulate an incoming email" button.

**Microsoft 365.** Password sign-in for IMAP is retired there. A Graph or OAuth connector is not built (INTEGRATIONS.md).
Confirm the hospital's mail host before planning.

## 2. Isolated test procedure (no patient can receive anything)

Pick one level. Start at A.

**A. Built-in sandbox (no mail server).** Keep `OUTBOUND_BULK_ENABLED=false`.
- Newsletter, Test send: a copy is kept in the application's **test mailbox** (viewable from the newsletter) and the
  answer says nothing was delivered. A test copy can only go to an active staff address.
- Email, **Simulate an incoming email** creates an incoming message (disabled in production).
- Any send to a patient is recorded `simulated`.

**B. Local mail catcher.** Install a local SMTP debugging server (for example `aiosmtpd`, which keeps messages in a
terminal or file) listening on `127.0.0.1:1025`, then set `SMTP_HOST=127.0.0.1`, `SMTP_PORT=1025`, `SMTP_SECURITY=none`,
`SMTP_FROM=test@hospital.invalid`, `APP_MODE=sandbox`, `OUTBOUND_BULK_ENABLED=true`. Use only **staff Email** for this
level (bulk uses STARTTLS, see above). Use a **non-synthetic** test contact with an address you own.

**C. Dedicated real mailbox.** Create a separate mailbox on the hospital or a test domain (never a staff member's own
inbox). Set `SMTP_SECURITY=starttls` (587) or `ssl` (465), and the IMAP values for the same mailbox, create a matching
mailbox in Email, Mailboxes, and use contacts whose addresses you control. Keep the list of authorised test recipients
in the test plan.

In every level, check **Settings, Integrations, Email, Test the connection**. It connects to SMTP, starts encryption,
signs in if a user is set, checks `SMTP_FROM`, and opens the IMAP inbox **read-only**. It sends and marks nothing.
Plain explanations are given for wrong password, unknown server, refused connection, timeout and TLS mismatch. A
passing test does not prove that delivery works: send one message to a test address afterwards.

## 3. What exists, checked in code

| Feature | State |
|---|---|
| Staff email: mailboxes, threads, drafts, send now or schedule, cancel scheduled, retry | Implemented, simulated tests |
| Threading | Incoming mail joins a thread by `In-Reply-To`/`References` (only when the sender is already a party), else by same sender and same subject (Re:, Fwd:, TR: removed) in an open thread, else a new thread. Replies carry `In-Reply-To` and `References` |
| Signature | One per staff member (My signature), appended as `-- ` plus text at send time |
| Attachments | Up to 5 per message, 5 MB each; PDF, PNG, JPG, DOCX, TXT; the first bytes must match the name. Incoming files of other types are dropped and the message notes it. Downloads are forced as downloads |
| HTML | Messages go out as plain text plus a simple HTML version; incoming HTML is shown as text only |
| Queue and retry | Scheduled messages are sent by the worker each cycle (up to 100). A failed send retries up to 3 attempts, waiting 5 then 10 minutes, then stays failed. Staff can retry or cancel |
| Duplicate prevention | A message is claimed before sending; incoming mail is de-duplicated by Message-ID per mailbox |
| Incoming reader | One IMAP inbox, unseen messages (up to 50 a cycle), marked seen only after filing; never in demo mode. Needs the worker or in-process scheduler running |
| Loop protection | Messages from the mailbox itself and automatic replies (`Auto-Submitted`) are ignored |
| Failed delivery | Permanent bounce reports (status 5.x.x) mark the sent message `bounced`, reopen its thread, and add the address to the suppression list |
| Newsletters | Draft, submit, approve, schedule, cancel; block-based studio; audience counted before sending (only people who agreed to email and not suppressed); per-recipient French or English; report counts sent, failed, skipped, simulated |
| Scheduled campaigns | Run by the worker at the scheduled time |
| Unsubscribe | Link in the body of every campaign and newsletter, signed with the server secret. The page needs a click on a button, so mail scanners cannot unsubscribe anyone. It sets the contact to opted out and adds the address to the suppression list |
| Suppression list | Reasons: unsubscribed, bounced, complaint, manual. Staff can add and remove entries. A bounce is never downgraded to an unsubscribe |
| Opens and clicks | Not tracked on purpose; the report says so |

**Missing or weak:**
- No `List-Unsubscribe` header (one-click unsubscribe in mail clients). Gmail and Yahoo expect it for bulk senders.
- Spam complaints are not received (no feedback loop). The "complaint" reason can only be added by hand.
- Soft bounces (4.x.x) and out-of-office replies are ignored. Bounce reading works only if bounces return to the IMAP
  mailbox, which depends on the envelope sender (`SMTP_FROM`).
- Bulk sender ignores `SMTP_SECURITY`; bulk messages have no explicitly set Message-ID or reply threading.
- Microsoft 365 / OAuth not supported.
- Email address and email consent must exist on the contact; a first-contact consent process is a hospital decision.

## 4. SPF, DKIM, DMARC for the hospital domain

The application does not sign mail. These are set at the domain's DNS and the mail provider. Ask the hospital's IT or
domain host:
- **SPF**: a DNS record that lists the servers allowed to send for the domain, including the one in `SMTP_HOST`.
- **DKIM**: the mail provider signs outgoing mail; publish its public key in DNS. Confirm the selector and that
  messages from this application are signed (send to a test mailbox and read the headers).
- **DMARC**: publish a policy. Start with `p=none` and a reporting address, read the reports, then move to `quarantine`
  when SPF and DKIM pass for all legitimate senders.
- Use a sender address on the hospital domain that matches `SMTP_FROM`, and a monitored reply address.
- Without these, newsletters will often land in spam or be refused. Send only a handful of authorised test messages
  until all three pass.

## 5. Still untested

- Every real server connection (SMTP send, IMAP read, TLS modes, bounce handling on a real bounce)
- Delivery to Gmail, Outlook and the hospital's own mail
- Attachments and HTML rendering in real mail clients
- Newsletter volume, throttling and provider limits
- Unsubscribe link behaviour behind the public HTTPS address (`PUBLIC_BASE_URL`)
- Deliverability (spam placement) with SPF, DKIM, DMARC in place

## 6. Go-live checklist

- [ ] Mail host chosen, account or app registration created, secrets stored outside Git
- [ ] SPF, DKIM, DMARC pass on test messages; `SMTP_FROM` on the hospital domain
- [ ] `PUBLIC_BASE_URL` is the public HTTPS address; unsubscribe link tested from a phone
- [ ] Bulk sender security mode fixed; `List-Unsubscribe` header decided
- [ ] Worker running (`python -m app.worker` or the in-process scheduler) and visible as healthy in Integrations
- [ ] Test newsletter to staff only, then a small group of authorised recipients, in English and French
- [ ] A bounce, an unsubscribe and a retry each tested and seen in the suppression list
- [ ] `OUTBOUND_BULK_ENABLED=true` set last, with hospital approval

## Bounce and delivery reports (Brevo)

1. Set `EMAIL_WEBHOOK_SECRET` on the server to 16 or more random characters, then redeploy.
2. In Brevo, add a **transactional** webhook to `https://brevo:YOUR_SECRET@YOUR-SITE/api/v1/public/email-events`.
3. Tick: delivered, hard bounce, invalid email, blocked, error, spam, unsubscribed.
4. Send one test newsletter and check that Brevo's webhook log shows a 200 answer.

Bounced, spam and unsubscribed addresses stop receiving bulk email. This only covers Brevo; Resend reports are not handled.
