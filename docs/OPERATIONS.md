# Operations guide (administrators and contact-centre staff)

## For contact-centre agents
- **Unified Inbox** shows every conversation. Blue badge = the AI is answering; amber = a human is.
- Click **Take over** to answer yourself. The AI stops immediately and stays silent until you click
  **Return to AI**. You cannot type a reply while the AI is in control (internal notes are always allowed).
- Escalated conversations (emergency, clinical question, request for a person, low confidence, failed
  verification) appear under *Needs a human*, highest priority first in your working order.
- **Resolve** closes the conversation and, if enabled, sends the patient a 1–5 satisfaction question.
- The AI never diagnoses or gives treatment advice, and neither should a written reply from the contact
  centre: pass clinical questions to the clinical team following the hospital protocol.
- Set your availability (top bar). Turn on two-step sign-in under **My Account**.

## For administrators
| Task | Where |
|---|---|
| Stop all AI replies at once | AI Governance → kill switch (reason required, audited) |
| Change what the AI may say | Knowledge Base (publish/archive), Services and Pricing (approve/retire) |
| Change how cautious the AI is | System Settings → confidence threshold |
| Emergency wording and keywords | System Settings → Emergency escalation (clinical approval required) |
| Switch model provider | Cloud Providers → Add → Test → Make default |
| Reminders, surveys, notifications | Automated Workflows |
| Website chat on/off + embed code | Website Chat |
| Users, roles | Users |
| Who did what | Audit Logs |
| Is everything up | System Health (simulated / unimplemented parts are labelled) |

## Backups and restore
1. Generate a key once and put it in the environment as `BACKUP_KEY` (command in `.env.example`).
   **Store a copy of the key away from the server** — a backup without its key is useless.
2. **Backups → Create backup now**, then **Verify** (re-reads the file, checks the SHA-256, decrypts, counts rows).
3. Copy the `.json.enc` files off the server regularly (not automated yet).
4. Restore rehearsal — do this before go-live and after every schema change:
   ```bash
   cd backend
   DATABASE_URL=sqlite:///./restore_test.db BACKUP_KEY=... python -m scripts.restore_backup data/backups/<file> --sha256 <hash>
   ```
   The script refuses to write into a database that already has users.
5. For production PostgreSQL also run native `pg_dump`/PITR backups; the logical export is a portable second copy.

Recovery objectives are whatever your backup frequency and rehearsal results support — record them here once measured:
RPO = ______  RTO = ______  last successful restore test = ______

## Deployment outlines (not yet exercised)
The same container images run everywhere; only managed services differ. No Terraform is provided yet.

| | AWS (proposed) | Azure | Google Cloud | On-premises |
|---|---|---|---|---|
| App | ECS Fargate or one EC2 with Docker Compose | Container Apps | Cloud Run (min 1 instance; run the worker separately) | Docker Compose on a hospital server |
| Database | RDS PostgreSQL | Azure Database for PostgreSQL | Cloud SQL | PostgreSQL container/VM |
| Secrets | Secrets Manager → env | Key Vault → env | Secret Manager → env | `.env` with strict file permissions |
| Model | Bedrock (IAM role) | Azure OpenAI | Vertex AI | Ollama or a cloud API |
| TLS / proxy | ALB or Nginx | built-in ingress | built-in | Nginx (`deploy/nginx.conf`) |

Run one API replica until the in-process pieces (WebSocket hub, rate limiter, scheduler) are moved to Redis.

## Troubleshooting
| Symptom | Likely cause / fix |
|---|---|
| Backend exits at start in production | Default `JWT_SECRET`, no `MFA_ENCRYPTION_KEY`, or `SEED_DEMO_DATA=true`: all are refused in production |
| `no such column users.mfa_secret` or similar | Database created by v0.1.0 — recreate it (see CHANGELOG) |
| Login always fails after several tries | Account locked for 15 minutes after 5 failures |
| AI answers "I don't have approved information" | No *published* document matches; check Knowledge Base → Retrieval testing; lower the threshold only with care |
| AI quotes no price | Price is still *draft*, not yet effective, or the service name does not match the question |
| Agent cannot send a reply | Take over first; on live WhatsApp, replies outside the 24-hour window need a template |
| Provider test fails | SDK not installed (`requirements-providers.txt`), secret env var missing, wrong model ID or region |
| Webhook returns 401 | `WHATSAPP_APP_SECRET` does not match the Meta app |
| Reminders show "needs template" | Live mode + outside 24-hour window: set an approved template name in Automated Workflows |
| Widget shows "unavailable" | Website chat disabled, wrong `data-api`, or the site's origin missing from `CORS_ORIGINS` |
| Dashboard looks stale | It refreshes every 30 s; realtime needs the `/ws` proxy (see `deploy/nginx.conf`) |

## Production readiness checklist
- [ ] All tests executed and passing on the target stack (PostgreSQL), results recorded in IMPLEMENTATION_STATUS.md
- [ ] Legal/privacy review completed; consent wording approved
- [ ] Clinical sign-off: emergency rules, emergency message, clinical-question handling, escalation protocol and out-of-hours cover
- [ ] Sample knowledge and illustrative prices removed; real content approved and published
- [ ] Real provider tested with staff; unit prices entered; budget set
- [ ] `APP_MODE=production`, strong `JWT_SECRET`, seeded admin password changed, MFA on for administrators
- [ ] TLS, rate limiting and CSP at the proxy; database not publicly reachable
- [ ] Backup key stored off-server; restore rehearsed
- [ ] WhatsApp: number verified, templates approved, opt-out tested, live flag enabled last
- [ ] Staff trained; kill switch drill performed
