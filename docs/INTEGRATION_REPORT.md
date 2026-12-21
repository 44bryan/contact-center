# Integration report: phases 1 and 2

21 December 2026. The redesign and the backend repairs are merged into `main`. Nothing was deployed to production.

## Repairs and their causes

| Area | Cause | Repair |
|---|---|---|
| Referrals, campaigns, newsletters, broadcasts, outreach | Routes and database models used different names, so creating a record gave error 500 | Models match the routes. No column changed |
| Schedules | A time with a time zone could not be compared | Converted to UTC first |
| SLA status | Read fields that do not exist (error 500), and could use the policy of another priority | New calculation, see [QUALITY_AND_TARGETS.md](QUALITY_AND_TARGETS.md) |
| Notifications | A new conversation has no owner, and only the owner was told | Everyone who can reply is told |
| Quality scores | Any role that can read conversations could write them, also about themselves, with any number | Separate permissions, four steps, a second person, checked values |
| Audit | Some entries were written after the save and lost, others were missing | Quality, workflows and targets are recorded |
| Unread count | A read-only role cleared it for the staff who answer | Only roles that can reply clear it |
| Sentiment correction | Read-only roles could change results | Closed |
| Referral author, WhatsApp message with a wrong setting name | Not saved / wrong text | Fixed |

## Database

Migration `0002_quality_review` adds four empty columns to `qa_scorecards`. It was tested up, down and up again. The development database was backed up, then migrated. All row counts were the same.

- Backup: `C:\Users\GROD\Pictures\micei-backups\micei_dev-2026-12-21-before-integration.db`
- SHA-256: `25963a9201f65b1c0d7ca03d36831a00cefd82f373eacdd4f347bf85d860690b`
- Code before the merge: Git tag `before-integration`

## Permissions

See [PERMISSIONS.md](PERMISSIONS.md). No default role lost a permission from the older list, but some actions that were open by mistake are closed.

## Tests

| Test | Result |
|---|---|
| Backend tests | 168 passed. They include all 14 roles, the clocks, repeated alerts, the migration, and every read address |
| 31 workflows in Chrome | All passed |
| Quality, targets, alerts and countdowns with 7 roles | Passed in Chrome, Firefox and WebKit |
| Menus and refused pages, all 14 roles | No refused request, no data on closed pages |
| Live messages between two people, sign-in, two-step sign-in, server down, offline | Passed |
| 36 pages in 6 combinations of size, theme and language | 216 views, 0 problems, with the axe accessibility rules |
| Merged application with the real development database | 216 views, 0 problems (reading only) |
| Independent review of the backend | 7 findings, all corrected or documented |

Not tested: Safari itself, real phones, screen readers, PostgreSQL, Docker, many users at the same time, and any real external service.

## What does not work yet

1. Campaigns, newsletters and broadcasts can be prepared and approved, but nothing sends them.
2. Patient records have no email address field.
3. Workflow steps are not carried out. Every run is a simulation and says so.
4. AI answers come from the example model until a provider is connected. Sentiment uses fixed rules.
5. The telephone and EHR connections are not built.
6. The author of a campaign can also approve it. Only documents and quality evaluations need a second person.
7. A supervisor cannot take over a conversation that another person holds.
8. Public holidays count as working days.

External services and what each one needs: [CREDENTIALS.md](CREDENTIALS.md).

## Start

```
cd backend
.venv\Scripts\activate
alembic upgrade head
uvicorn app.main:app --reload --port 8000

cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Run only one backend for each database.

## Go back

Stop the backend. Run `git revert -m 1 <the merge commit>`. The extra columns do not disturb the older code, so the database can stay as it is.

## Ready for production?

**No.** It is ready for local use and for a demonstration. Before real patients use it:

- approval of the hospital, and a test installation with PostgreSQL and HTTPS
- new passwords, a strong `JWT_SECRET`, demonstration data switched off, two-step sign-in for administrators
- a real AI provider tested in English and French, and the emergency wording checked by a clinician
- WhatsApp tested with a test number, approved templates and a working opt-out
- a restore test of the backup, a load test, and a check with a screen reader and real phones
- the update of React Router to version 7
