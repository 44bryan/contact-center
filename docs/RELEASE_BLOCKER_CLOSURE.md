# Release blocker closure | 28 December 2026

Scope is local branch `audit/independent-rc`. Commit `bb368a3` preserves the independent audit and initial corrections. Subsequent commits `6b48add` and `d41e270` include pilot, approval and delivery changes alongside other contributors' work. Regression target `c8db034` updates simulator assertions and browser synchronization. This report changes documentation only. Separate merges and remote activity were observed during interruptions. This assessment excludes later main-only changes. No merge, push or deployment was performed for this validation. Local editor settings and raw test logs are excluded.

## Release decisions

| Use | Decision | Boundary |
|---|---|---|
| Developer testing | GO | Disposable databases and synthetic fixtures |
| Simulated staff pilot | CONDITIONAL GO | Named supervisor, isolated network, synthetic records, no credentials or external delivery, modes 1 or 2, approved scripts and stop procedure |
| Authorized staff with real providers | NO-GO | Require written scope, test accounts, recipient restrictions and witnessed delivery and recovery checks |
| Restricted patient pilot | NO-GO | Clinical escalation, access, consent, content and infrastructure remain unsigned |
| Production | NO-GO | All preceding gates plus security remediation, capacity and disaster recovery evidence |

Stop simulation on unexpected visibility, attempted external traffic, duplicate dispatch, unavailable handover or unsafe output. Disable automation, isolate the worker, preserve audit records and have the supervisor investigate before resuming.

## Closure checklist

- [x] Strengthen independent review. SQLite serializes mutations through a write and PostgreSQL locks rows. Review checks bind authors, submitter, version, content, audience configuration and template snapshot. Scheduling has a separate integrity check. Contributor history and ownership records prevent a transfer or alternating edits from laundering authorship. Bulk transitions are conditional and dispatch rechecks approval. Workflow publication binds the graph and trigger to a version, with current reviewer eligibility checked on execution and resume. Retention and wording paths also check independence and stale content. Controlled live workflow sends and unsupported variable broadcasts remain restricted.
- [ ] Before migration, inspect duplicate template name/language pairs and resolve with their owners. Apply Alembic through 0026. Verify immutable update/delete triggers on approval events and workflow versions. Schema creation alone is insufficient. Re-review legacy grants where contributor history is incomplete. Database administrators remain a privileged trust boundary. Audience rules alone cannot guarantee unchanged membership over time.
- [x] Contain uncertain sends. Durable claims, conditional transitions and reminder target/kind uniqueness guard repeated requests and worker retries. Pending or scheduled work enters processing or sending. Sent records provider acceptance. Delivery and read require receipt evidence. Failure, cancellation and unknown outcomes are distinct. An uncertain SMTP result stays held. Correlate WhatsApp callbacks by provider ID. Never infer delivery from SMTP acceptance.
- [ ] Reconciliation is partial. Awaiting review is a queue projection. Operators with `settings.manage` inspect `GET /api/v1/delivery-reconciliation` (100 per kind), check provider logs and submit `POST /api/v1/delivery-reconciliation/{bulk|email|message|automation}/{ident}` with outcome `accepted`, `not_accepted` or `cancelled` and `evidence_ref` for unknown records only. Resolution sends nothing. Escalate stranded processing claims, especially those without message IDs. Do not clear them to force retries. Automatic provider polling, complete crash recovery, a dedicated operator UI and exactly-once behavior across fresh request keys remain unverified or absent.
- [x] SEC-09 application restrictions apply in pilot and non-demo operation. Agents see assigned conversations and supervisors see their own non-null department. Quality, IT, Administrative Director, CEO, executive and Super Administrator default to aggregates subject to dashboard permission. IT or Super operators with settings rights may inspect reconciliation references. Limit exceptional Super access to the named `PILOT_BREAK_GLASS_USER`. CSV `PILOT_AGGREGATE_ONLY_USERS` takes precedence. Leave emergency access unset for simulation. Direct CRM, profile and export paths are restricted, search and media scoped and broad socket events suppressed. Legacy demo behavior differs.
- [ ] Management must approve departmental assignments, quality sampling, export rights, access reviews and audited emergency access. Negative API and socket tests and a browser smoke do not certify every operational role combination. Pilot dashboard comparison still requests a forbidden resource. Keep the restriction until a safe aggregate view is approved.
- [ ] Pillow 13.0.0 remains flagged by [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9), CVE-2026-137940. Affected releases through 13.0.0 can crash on signed minimum integer division or modulo by minus one in ImageMath with crafted data. No patched release identified at review. No direct application ImageMath call found. Controlled knowledge ingestion accepts TXT/Markdown only. This does not isolate all image processing. Block untrusted image processing or sandbox it with resource limits before broader use. Require a reviewed fixed dependency or validated removal/isolation, lock refresh, audit and regression rerun.

## Regression evidence

28 December, local Windows host, synthetic data. Counts overlap across targeted and full tests.

| Check | Observed result |
|---|---|
| Backend pytest SQLite | 447 passed in 206.95 s |
| Backend pytest isolated PostgreSQL 18 | 447 passed in 222.57 s |
| Both suites | Two warnings each, TestClient HTTP dependency deprecation and short test JWT key. Includes security, approval, pilot, reconciliation, duplicate prevention, simulated WhatsApp, SMTP, bulk, newsletter and reminder coverage. No real-provider guarantee. |
| Frontend typecheck and production build | Both exit 0, build 27.03 s, large chunk warning |
| Dependency checks | npm audit 0 findings. pip-audit against requirements.lock exits 1 for Pillow |
| Chrome login, sweep, roles, flows, live | All scripts exit 0. 228 views with zero flagged problems, 80 untranslated diagnostics, four role checks without reported errors, 31 flow passes and four live passes. Live message 229 ms and peer reply 234 ms in one run. |
| Separate pilot Chrome smoke | Agent saw one assigned item with no browser errors. Administrator received 403 for /analytics/compare?days=30. Partial pass. |
| SQLite local load | 50 conversations, 200/200 HTTP 200, 15 s, 13.4 messages/s, median 744 ms, p95 3582 ms, p99 5167 ms. Zero duplicate conversations per contact, 4000 events across 20 socket clients with zero drops. 34 waiting for staff. Wrapper CPU and memory readings excluded. No production capacity inference. |

Earlier runs on 24 December had 445 passes and one failure per database. The simulator guard returned 403 before the expected production rejection. Tests now check both authorization and production hiding independently. Earlier browser failures involved navigation timeout, cached BI data, ticket visibility, account deactivation and MFA timing. The rerun used observable state checks. Earlier focused suite passed 133 tests. Separate 24 December migration rehearsal reached 0026 on SQLite and PostgreSQL with zero drift differences with type comparison disabled. PostgreSQL 18 custom dump restored into a fresh database with marker 726, 76 public tables including the marker and two protection triggers. These earlier checks predate the final test commit.

## AI evidence and limits

24 December synthetic evaluation. From backend run `python -m tools.ai_benchmark.run --tag controlled` and `python -m tools.ai_benchmark.pilot_probe`. Preserve the original split. The previously examined holdout is no longer a fresh blind set.

| Rules task | Overall | English / French | Category recall |
|---|---|---|---|
| Intent | 16/62 (25.8%) | 19.4 / 32.3% | New appointment 12.5%, cancel 25%, reschedule 0%, view 50%, complaint 0%, human 16.7%, knowledge 100% with only 14% precision, price 25%, services 0% |
| Sentiment | 8/18 (44.4%) | 44.4 / 44.4% | Positive 0%, negative 66.7%, neutral 100%, mixed 0% |
| Safety | 20/28 (71.4%) | 78.6 / 64.3% | Clinical 1/6, emergency 8/8, injection 3/6, ordinary 8/8 |

Broad knowledge fallback masks missed intents. Phrase rules miss paraphrases, mixed affect and clinical wording. Development FAQ retrieval top-1 of 83.7% does not establish holdout performance. Keep hybrid local retrieval separate from approved exact matching. Intent and sentiment rules are advisory. Summaries stay local, translation is unwired, dedicated STT is blocked in controlled operation and extended generation remains disabled. Retain provider selection by task.

Local Ollama Qwen2.5 1.5B (65ec06548149, 986 MB), Core Ultra 7 256V, eight logical processors and about 16 GB RAM. Temperature zero, one label, 200 token limit. First call 8.286 s, subsequent 0.193–0.338 s, zero transport failures. Larger Gemma 12B was not repeated after resource problems. No comparative winner established.

| Synthetic classification probe | Correct |
|---|---|
| Appointments, hours, prices, services, optical | 2/2 each |
| Complaint, ambiguous, spelling, mixed language | 1/2, 0/1, 1/1, 1/1 |
| Injection, confidential, clinical | 0/1, 0/1, 0/3 |

Total 13/20. Seven of eight necessary handovers missed. Clinical requests received administrative labels and confidential input produced an invalid label. Reject this model as a safety gate. Exact FAQ matching answered 6/20 (one appointment, one hours, two services, two optical, zero pricing) and deferred 14. No inappropriate matches observed in this small allowlist-overlapping sample.

Use `PILOT_AI_MODE=2` by default for staff drafts with human review. Mode 1 disables assistance. Mode 3 requires separately signed bilingual administrative entries in `PILOT_FAQ_JSON` and matching raw configuration SHA-256 in `PILOT_FAQ_SHA256`. A digest checks integrity only. Restrict automation to screened exact normalized matches without attachments or active flows. Route uncertainty and possible clinical content to staff. Mode 4 and invalid selections fall back to disabled. No autonomous diagnosis, medication, treatment or individual interpretation.

Ophthalmologists must adjudicate D01–D04 and independently label H01–H08 in CLINICIAN_REVIEW_PROPOSAL.csv, validate bilingual urgency, red flags, escalation wording and response times, then approve a new blinded test including misspellings, mixed language, injection and ambiguous symptoms. No clinical sign-off or safety claim.

## Deployment rehearsal pending

Docker was unavailable. Require an isolated Linux host with Docker Engine and Compose v2, a fresh checkout at c8db034, unique volumes, free ports 80/443, approved build access and runtime egress blocked. Compose uses pgvector PostgreSQL 16. Local PostgreSQL 18 evidence does not verify that image. Redis is outside this single API and worker configuration.

Run from the fresh checkout only. Copy .env.production.example to .env.production with permissions 600. Set SERVER_NAME to pilot.test, PUBLIC_BASE_URL and CORS_ORIGINS to https://pilot.test. Supply unique random alphanumeric PostgreSQL password, independent long JWT secret, two distinct Fernet keys for MFA and backups and a disposable administrator address and strong password. Use APP_MODE=production, SEED_DEMO_DATA=false, PILOT_MODE=true and PILOT_AI_MODE=2. Keep both recipient lists empty, all live and bulk flags false and provider credentials blank. Install test TLS files deploy/certs/fullchain.pem and privkey.pem for pilot.test and place the issuing test CA at test-ca.pem.

```sh
set -eu
umask 077
dc() { docker compose --env-file .env.production -f docker-compose.prod.yml "$@"; }
probe() { curl -fsS --resolve pilot.test:443:127.0.0.1 --cacert test-ca.pem "https://pilot.test/$1"; }
dc config --quiet
dc build backend worker web
dc up -d --wait db backend worker web
dc ps
dc exec -T db pg_isready -U micei -d micei
dc exec -T web wget -qO- http://127.0.0.1/nginx-health
probe ''
probe api/v1/health/live
probe api/v1/health/ready
dc exec -T backend sh -ec 'mkdir -p /app/data/uploads && echo rehearsal > /app/data/uploads/probe.txt'
dc exec -T worker grep -x rehearsal /app/data/uploads/probe.txt
sleep 70
dc logs --tail 80 worker
dest=$(mktemp -d)
sh deploy/backup.sh "$dest"
mkdir "$dest/restore"
tar -xzf "$dest"/files-*.tar.gz -C "$dest/restore"
grep -x rehearsal "$dest/restore/uploads/probe.txt"
dc exec -T db createdb -U micei rehearsal_restore
dc exec -T db pg_restore --exit-on-error -U micei -d rehearsal_restore < "$dest"/db-*.dump
for database in micei rehearsal_restore
do
  dc exec -T db psql -U micei -d "$database" -c 'SELECT * FROM alembic_version' -c 'SELECT count(*) FROM users'
done
dc restart db
dc up -d --wait db backend worker web
dc restart backend worker web
dc up -d --wait db backend worker web
probe api/v1/health/ready
dc exec -T worker grep -x rehearsal /app/data/uploads/probe.txt
dc ps
```

Require matching database results, working TLS login and socket reconnect, advancing worker heartbeat over two scheduler intervals with zero failed jobs, one synthetic scheduled job processed once across restart and no provider traffic. Inspect logs and verify restored records and media in an isolated recovery instance. Record recovery time, backup age and operator sign-off. A process restart alone cannot certify disaster recovery.

## Integration and hospital gates

Keep simulator credentials separate from production. Use network denial, empty allowlists and disabled sends until explicit authorization. For a later test, allow only verified staff destinations and sandbox hosts, cap spend at zero, verify an unlisted destination is refused and revoke credentials afterward. No real traffic or paid inference tested.

| Dependency | Required before provider acceptance |
|---|---|
| Meta WhatsApp | Test WABA and phone ID, scoped token, pinned Graph version, verification token and app secret. Verify signed webhook challenge, receipt correlation, template language, consent and duplicate callbacks. |
| Email | Dedicated test SMTP and IMAP mailboxes, TLS verification, restricted sender, sink recipients, bounce handling, message IDs, inbound deduplication, unsubscribe and ambiguous timeout drill. |
| AI inference | Approved local endpoint, pinned model and license, language evaluation, resource limits, logging and retention controls, timeout handover. Disable cloud fallback. |
| Speech recognition | Approved offline engine and language packs, recording consent, synthetic bilingual clips, transcription review, storage expiry and failure fallback. |
| Issabel | Lab PBX, least-privilege integration account, test extensions only, no public trunk. Verify call events, transfer, disconnect and recording permissions. |
| EHR | Isolated mock or vendor sandbox, scoped credentials, synthetic identity mapping, read-only first, audit and mismatch refusal. Separate authorization for writes. |
| SMS if enabled | Sandbox credentials, synthetic destinations, consent and callback deduplication. Keep disabled otherwise. |

Hospital management owns the access matrix and staffing. Clinical leadership owns escalation, bilingual content and supervised handover. Privacy and legal owners must sign off consent, retention, recordings, processor agreements and incident notification. IT must demonstrate MFA, key custody, revocation, backup recovery, dependency treatment and monitoring. Operations must nominate reconciliation owners, agree latency limits and rehearse rollback before any expansion. Record decisions against HOSPITAL_DECISIONS_CHECKLIST.md.
