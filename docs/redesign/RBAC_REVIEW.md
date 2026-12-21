# Review of permissions: quality scores and related actions

21 December 2026. **Done.** This was the review before the repair. The result is in [PERMISSIONS.md](../PERMISSIONS.md).

Correction: an earlier version of this work said that existing databases need a manual role update. That was wrong. The backend applies the default permissions of system roles each time it starts.

## Finding

**Any role that can read conversations can create, change and overwrite quality scores. This includes the Auditor.** I tested it by calling the server directly on a copy of the database.

| Role | Read scores | Create a score | Change any score |
|---|---|---|---|
| Super Administrator | Yes | Yes | Yes |
| Auditor | Yes | **Yes** | **Yes** |
| IT Administrator | Yes | **Yes** | **Yes** |
| AI Administrator | Yes | **Yes** | **Yes** |
| Contact Centre Agent | Yes, including scores of colleagues | **Yes** | **Yes, including their own** |
| Quality Assurance Officer | Yes | Yes | Yes |
| Contact Centre Supervisor, Manager | Yes | Yes | Yes |
| Executive, Finance, Appointment Officer, Department Manager, Knowledge roles | No | No | No |

Also confirmed:

- An Auditor changed a score that another person wrote. The server answered 200.
- An Auditor saved a score of 999 out of 45 for a person who does not exist. The server answered 200.
- **None of this is recorded.** `create_scorecard` writes its audit entry after `db.commit()`, so the entry is lost. `update_scorecard` writes no audit entry. After all the tests, `GET /audit?action=qa` was empty.

## Is it a defect?

Yes. The permission list in `backend/app/core/security.py` already contains `qa.view` and `qa.manage`, and the Auditor role is built only from permissions that end in `.view`. So the intent is that an Auditor reads and does not write. The five routes in `backend/app/api/routes/extras.py` check `conversations.view` instead. No role has `qa.manage`, and nothing in the backend uses it.

## What the new interface does today

It hides **New evaluation** from Auditor and IT Administrator, the two roles that have `qa.view`. This only avoids confusion. **It does not protect anything**, because the server still accepts the request.

## Recommended change

| Endpoint | Now | Proposed |
|---|---|---|
| `GET /qa/scorecards`, `GET /qa/scorecards/{id}`, `GET /qa/summary` | `conversations.view` | `qa.view` |
| `POST /qa/scorecards` | `conversations.view` | `qa.manage` |
| `PUT /qa/scorecards/{id}` | `conversations.view` | `qa.manage`, and only the person who wrote it or a manager |

Roles:

| Role | Add |
|---|---|
| Quality Assurance Officer | `qa.view`, `qa.manage` |
| Contact Centre Supervisor | `qa.view`, `qa.manage` |
| Contact Centre Manager | `qa.view`, `qa.manage` |
| Auditor, IT Administrator | Nothing. They already have `qa.view` |

With the same change: check that each score is from 1 to 5, that the person and conversation exist, that nobody scores themselves, and write the audit entry before the commit, for both create and update.

### Consequences

- Auditor and IT Administrator keep reading and lose writing.
- **Agents and AI Administrators lose the page.** If agents should see their own scores, that needs a new rule (own scores only). Please decide.
- **Existing databases need a data step.** Roles are copied to the `roles` table when the database is first filled, so changing `security.py` does not update a running system. The three roles must be updated in Users & Roles or by a small script. Without it, nobody except the Super Administrator could score after the change.
- The frontend rule in `Engagement.tsx` and the menu entry in `App.tsx` must change to `qa.view` and `qa.manage` at the same time.

## The same pattern elsewhere

| Action | Now | Risk | Recommendation |
|---|---|---|---|
| `POST /analytics/sentiment/{id}/correct` | `dashboard.view` | Read-only Executive and Auditor can change results. This one is audited | `settings.manage` or `qa.manage` |
| Approve a campaign, newsletter or WhatsApp broadcast | `settings.manage` | The author can approve their own message to patients | Require a second person, as for documents |
| Approve a price | `pricing.approve` | The person who proposed it can approve it | Require a second person |
| Approve a document | Second person, but a Super Administrator is exempt | One person can write and publish what the AI tells patients | Confirm that this exemption is wanted |
| `campaigns.*`, `referrals.*`, `workflows.manage`, `reports.*` | In the list, not used by any route | Granting them has no effect, which misleads administrators | Use them in the routes, or remove them |
| `GET /sla/policies` | `conversations.reply` | IT Administrator can open the page but not read the policies | Accept `settings.manage` as well. Until then the menu hides the page for that role |
