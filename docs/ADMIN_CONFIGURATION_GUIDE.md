# Administrator configuration guide

For the Super Administrator and IT Administrator. Everything here is configured without touching code; secrets stay in the server's environment file and are never shown in the application.

## Who can change what

| Area | Where | Who |
|---|---|---|
| Bulk-message approvers and reviewers | Users and roles, "Who approves bulk messages" | Super Administrator only |
| Roles an IT Administrator may manage | Users and roles, "Roles an IT Administrator may manage" | Super Administrator only |
| Session lengths, sign-in security | Settings, System | Super Administrator, IT Administrator |
| Providers, per-task AI routing, limits | AI, Providers and Governance | Super Administrator, IT Administrator |
| Channels (e-mail, WhatsApp, SMS, speech) | Integrations (setup centre) | Super Administrator, IT Administrator |
| WhatsApp templates | WhatsApp templates (view: agents; manage: supervisors and managers; submit to Meta: IT and Super Administrator) | as listed |
| Pilot mode, test recipients | Server environment (`.env.production`) | The person who deploys |
| Active sessions, forced sign-out | My account; Users, "Sign out all sessions" | Self; Super and IT Administrator |

## First-time set-up order

1. Environment file from `.env.production.example`: secrets, `APP_MODE`, `PILOT_*`, `SERVER_NAME`. Never commit it.
2. Start the stack (`docs/DEPLOYMENT_SPEC_FINAL.md`); first sign-in with the seeded administrator; change the password.
3. Settings: hospital name, opening hours, departments, emergency message wording (hospital-approved), languages.
4. Users and roles: create accounts with the least role needed. Add the Administrative Director and Deputy only after the hospital confirms (checklist item 1).
5. Integrations: for each channel enter the values in the environment file, restart, and use **Test connection**. Tests never send a patient message.
6. AI: choose a provider per task; keep "staff only" replies until the hospital approves more; review the benchmark.
7. Knowledge base: upload approved documents only; they are checked for size and archive bombs; review the chunks.
8. WhatsApp templates: seed the hospital drafts, have the hospital approve the wording (recorded), then submit to Meta when connected.
9. Take a backup and run `deploy/check.sh`.

## Bulk-message approval, in short

Draft, Submitted, Reviewed, Approved, Scheduled, Sending, Completed. The author or submitter can never review, approve or reject their own item; only the configured roles can; any change to wording, audience or delivery settings cancels the approvals; scheduling needs a current approval; the worker re-checks before sending; every step is in the history (Approval history on the item) and in the audit log. Workflows that message patients can only be published by an approver role who is not the last editor.

## Sessions

Access tokens last 15 minutes and renew silently. Inactivity and absolute limits are in Settings. Sign-out, password change, deactivation, role change and forced sign-out end sessions at once, including live connections.

## Limits and protection

`API_RATE_LIMIT_PER_MINUTE` (default 600 per person) answers "too many requests". Set a per-address limit in the reverse proxy too (`deploy/nginx.prod.conf.template`).
