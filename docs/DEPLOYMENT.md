# Deployment

**Status: written, not yet run.** No Docker or PostgreSQL was available where these files were written. Rehearse every
step on a test server with synthetic data, and record the results, before any hospital use. Going into production needs
separate approval.

## What runs
| Service | Purpose | Reachable from |
|---|---|---|
| `web` | Nginx: HTTPS, the interface, proxy to the API, rate limits, security headers | ports 80 and 443 |
| `backend` | API, live updates and the background scheduler | the internal network only |
| `db` | PostgreSQL 16 | the internal network only |

Run one `backend` instance. Live updates, rate limits and the scheduler live in that process; running two would send
reminders twice and split live updates. **Redis is not used by the application yet**; moving those three to Redis is
the work needed before a second instance.

## First installation
1. A server with Docker and the Compose plugin, a DNS name, and only ports 80/443 (and administration) open.
2. Put the certificate chain and key in `deploy/certs/fullchain.pem` and `deploy/certs/privkey.pem`
   (hospital certificate authority, or a public one). They are ignored by Git. Plan their renewal.
3. `cp .env.production.example .env.production`, fill it in, `chmod 600 .env.production`.
   Keep copies of `JWT_SECRET`, `MFA_ENCRYPTION_KEY` and `BACKUP_KEY` **off the server**.
4. `docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build`
5. `docker compose -f docker-compose.prod.yml --env-file .env.production ps` — all services should be `healthy`.
6. Sign in, change the administrator password, turn on two-step sign-in.

For a rehearsal set `APP_MODE=sandbox` in `.env.production`.

## Database changes
The backend runs `alembic upgrade head` before it starts. Before an upgrade: run `deploy/backup.sh`, try the upgrade on a
restored copy, then `up -d --build`. To go back, restore the backup taken before the upgrade together with the previous
version of the code; do not rely on `alembic downgrade`.

## Backups and restore
`deploy/backup.sh /srv/micei-backups` saves the database and the uploaded files (including email attachments). Run it
nightly and copy the files to another machine; they contain patient data, so encrypt them there. The encrypted export on
the Backups screen is a second copy of the records and does **not** include uploaded files.

Restore into an empty installation:
```sh
c="docker compose -f docker-compose.prod.yml --env-file .env.production"
$c up -d db
$c exec -T db pg_restore -U micei -d micei --clean --if-exists < db-STAMP.dump
$c up -d
$c exec -T backend tar -C /app/data -xzf - < files-STAMP.tar.gz
```
Last successful restore test: ______  Recovery point: ______  Recovery time: ______

## Monitoring and logs
- `deploy/check.sh https://your-host /srv/micei-backups` checks the application, backup age and disk space. Point a
  cron job or monitoring tool at it and decide who is told.
- System Health in the application shows each integration, and says which are simulated.
- Logs: `docker compose ... logs -f backend web` (rotated, 5 × 10 MB). They may contain technical identifiers; restrict
  who reads them.

## Before real use
- [ ] Rehearsal on PostgreSQL, including the test suite and a restore
- [ ] Hospital approval for production, privacy review, clinical sign-off of emergency and out-of-hours messages
- [ ] Opening hours, mailboxes, staff languages and AI limits configured
- [ ] Each external connector authorised and tested (see INTEGRATIONS.md)

## First start and AI provider addresses

Outside demo mode the first start stops unless `SEED_ADMIN_EMAIL` is a real address and `SEED_ADMIN_PASSWORD` is strong
and not the demonstration one. AI provider addresses are limited to the common providers; add others to
`AI_ALLOWED_HOSTS`, and unusual secret names to `AI_SECRET_ENV_ALLOW`.
