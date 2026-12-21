# Quality evaluations and reply targets

## Quality evaluations

`draft` → `submitted` → `reviewed` → `approved`. A reviewer can return an evaluation to `draft` with a reason.

- Nine areas, each from 1 to 5. A draft may be incomplete. A submitted evaluation may not.
- Only the writer changes the scores. A manager who disagrees returns the evaluation.
- The writer, the reviewer and the approver: the writer cannot review or approve. One manager may do both the review and the approval of another person's evaluation.
- The person evaluated sees the result, and gets a notification, after approval. This is also true for supervisors and quality officers.
- Every step is in the audit log (`qa.*`). A deletion keeps the full content in the audit log.
- Drafts are not counted in the averages.

## Reply targets

A policy applies to conversations with the same priority. A policy for a department wins over a general one. If two active policies match equally, the older one is used.

**First reply.** If the assistant keeps the conversation, its answer counts. If staff receive the conversation, the clock starts at that moment and only a staff reply stops it. The automatic "someone will reply" message does not count.

If the patient waits for nothing, no clock runs. Examples: a reminder that we sent, a confirmed STOP, a chat that staff only opened.

**Resolution.** Runs only while staff hold the conversation.

**New case.** When a patient writes again after the case was resolved, both clocks start again.

**Working hours.** Counted in the hospital's time zone (Africa/Douala) with the start, end and days of the policy. Public holidays are not known to the system and count as working days.

### Alerts

The backend checks every minute.

| Moment | Who is told |
|---|---|
| Passed to staff | The person who holds the conversation. If nobody does: everyone who can reply |
| 80% of the time has passed | The same people |
| Deadline passed | The same people, and everyone with `sla.supervise` |

- When the conversation has a department, staff of other departments are left out.
- Each alert is sent once for each clock. The database refuses a second one, also when two workers run.
- Deadlines that passed before alerts started, or before a policy was created or changed, are ignored. This prevents a burst of alerts after an update.
- A late reply is not counted as an escalation, so the escalation figures stay correct. It is recorded as `sla.breach`.
- An alert opens the conversation.

### Results

SLA Policies → Results shows replies on time and late by day, channel and priority, the average times and the conversations that are late now. Conversations in the period are measured against the policies that are active now, so a changed policy also changes earlier results.

## For other programs that use the API

- `POST /qa/scorecards` still saves as `submitted` when no status is given, but every area must now have a score from 1 to 5. Send `"status": "draft"` for a partial one.
- Roles that the hospital created itself need `qa.view` (or `qa.view_own`) to read evaluations. Permission to read conversations is no longer enough.

## Limits

- A supervisor cannot take over a conversation that another member of staff holds. This rule existed before.
- The results are calculated from the messages each time. For a very large number of conversations this will need stored results.
