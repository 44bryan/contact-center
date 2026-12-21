# Backend changes that need approval

21 December 2026. **Approved and done.** This was the request before the repair. See [PERMISSIONS.md](../PERMISSIONS.md) and [QUALITY_AND_TARGETS.md](../QUALITY_AND_TARGETS.md).

## 1. Creating referrals, campaigns, newsletters, broadcasts and outreach events fails

This is an existing fault, older than the redesign. The routes and the database models use different names, so the server returns error 500.

| Action | Result today |
|---|---|
| Create a referral | Error 500, **but the referral is saved**. After that, the referral list returns error 500 for everyone, every time |
| Create a campaign, newsletter, WhatsApp broadcast or outreach event | Error 500, nothing is saved |

The new screens for these pages are complete. With this fault, they show a clear message but cannot create anything.

**Do not create a referral on a system that matters until this is repaired.** One saved referral makes the page unusable.

**Repair, ready on the branch `proposal/backend-fixes`:** two files, `backend/app/db/models.py` and `backend/app/api/routes/campaigns.py`. It adds the missing names to the models. It does not change the database structure, the endpoints or the permissions. With it, every create and approve action works in the browser tests. The backend tests give the same result as before, plus new tests for these actions.

One point to know: references such as `CMP-4B6C3A` are made from the record ID, because the database has no column for them.

## 2. Quality scores

See [RBAC_REVIEW.md](RBAC_REVIEW.md). Needs a decision about roles.

## 3. Smaller faults

| Fault | Effect | Suggested repair |
|---|---|---|
| `GET /sla/status/{conversation}` returns 500 when a policy exists | Late replies cannot be shown | Correct the fields it reads |
| Audit entries are written after `db.commit()` for quality scores and for creating, publishing and running workflows | These actions are missing from the audit log | Write the entry before the commit |
| Alerts are created only when a conversation is passed to staff while it already has an owner, which almost never happens | The Notifications page stays empty | Also alert the staff who can answer |
| Two backend tests fail (`test_simultaneous_takeover`, `test_budget_is_validated_together`) because the test run reaches the sign-in limit | Test noise. It was the same before this work | Turn the limit off in tests |

## 4. Figures that the approved design would like, but the server cannot give

These are not shown in the application. Nothing is invented in their place.

| Figure | What is needed |
|---|---|
| Busiest hours | Conversations counted by hour and weekday |
| AI and staff work for each day | Daily counts split by who answered |
| Work done by each member of staff | Counts by person, with a decision on who may see them |
| Missed calls, waiting time and handling time | Data from the telephone system |
| Reply targets met | The repair of the SLA status, then a summary |
| Patient comments and names in Feedback | The survey records only a number from 1 to 5 |
| Staff names for roles that cannot manage users | A small list of names, without emails. Today these roles see a short code |
| Correcting a sentiment result | The list does not return the result ID |

## 5. Dependency

`npm audit` reports known problems in `react-router-dom` 6 (one high, one moderate). They were there before the redesign. They concern links that are controlled by an attacker. The application checks notification links itself, and refuses addresses outside the application. The complete repair is version 7, which is a larger upgrade and should be a separate task.
