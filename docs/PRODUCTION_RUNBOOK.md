# Production runbook: upgrade, rollback, backup, recovery

Companion to `DEPLOYMENT.md` (installation) and `POSTGRESQL_MIGRATION.md`. **Nothing here has been run on a hospital server or on Docker; rehearse on a test server first. Deploying needs the hospital's separate approval.**

## Environment
Copy `.env.production.example`, fill it in, keep it out of Git (`chmod 600`). Keep `JWT_SECRET`, `MFA_ENCRYPTION_KEY`, `BACKUP_KEY` and the database password in the hospital's password manager as well as on the server. Provider keys (WhatsApp, SMTP, AI) are set here only, never in the interface or Git. Variables for the database pool: `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`. Email: `SMTP_SECURITY` = `starttls` (default), `ssl`, or `none` (only for a mail server on the same machine).

## Services and the worker
`docker-compose.prod.yml` runs web (Nginx), backend and PostgreSQL. By default the backend runs the scheduler inside the API process, so run one backend only. To run the background jobs separately (recommended once a second API process is wanted), start `python -m app.worker` as its own service with `RUN_SCHEDULER=false` on the API. Settings, Integrations shows a "Background worker" row that turns green only when a cycle ran in the last 5 minutes.

## Upgrade
1. Announce a short window. 2. `deploy/backup.sh /srv/micei-backups`. 3. Restore that backup to a spare database and run `alembic upgrade head` there; check `python tools/migration_drift.py` prints `0 differences`. 4. `docker compose ... up -d --build`. 5. Check `ps` is healthy, sign in, send one test message to an authorised test number. 6. Record the version and time.

## Rollback
Do not use `alembic downgrade` in production. Stop the stack, restore the backup taken in step 2 (database and files) and start the previous version of the code. Messages received after the backup are lost unless re-entered, so upgrade at a quiet hour.

## Backups
Nightly `deploy/backup.sh` (database dump and uploaded files), copied off the server and encrypted there; keep daily for 14 days and monthly for 12 months unless the hospital sets other periods. The encrypted export in Backups is a second copy of the records, without uploaded files. A backup that has never been restored is not a backup: restore one to a spare machine every quarter and record the result and the time it took.

## Recovery from a lost server
New server with Docker, same `.env.production`, `up -d db`, `pg_restore` the latest dump, restore the files archive, `up -d`. Expected recovery time and recovery point are to be measured in a rehearsal and written into `DEPLOYMENT.md`; they are unknown today.

## Health and monitoring
`/api/v1/health/live` and `/health/ready`, `deploy/check.sh`, Settings, Integrations (worker, database, providers, webhooks), and System Health. Logs rotate at 5 x 10 MB. Decide who is alerted when the worker row or a backup check fails; no alerting service is configured.

## Restart behaviour
Containers use `restart: unless-stopped`. The worker and API pick up pending reminders and queued messages after a restart because the queues are in the database. Not yet tested by pulling the power.

## Staging
For a staging copy use the same compose file with `APP_MODE=sandbox`, a separate database and synthetic data, and the provider test accounts only. Never point staging at real patient records or real WhatsApp numbers.
