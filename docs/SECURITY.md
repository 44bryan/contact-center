# Security, privacy and AI safety (v0.1.0)

This describes the controls that exist in the code today and the ones that do not. Technical
controls alone do not make the platform compliant with any regulation.

## Trust boundaries

| Boundary | Treated as | Control |
|---|---|---|
| Patient messages | Untrusted data | Screened for emergencies / injection; never concatenated into instructions; redacted before reaching a model |
| Retrieved documents | Untrusted data | Only published documents; instruction-like lines stripped; wrapped in `<sources>` |
| Model output | Untrusted data | Validated (no diagnosis/prescription wording, no price absent from sources, length); never treated as proof of an action |
| Webhooks | Untrusted until verified | HMAC signature check; unsigned requests rejected; message ids de-duplicated |
| Browser | Untrusted | Every route checks the JWT and the role's permissions on the server |
| Model provider | External processor | Receives the question + approved public text only; provider switch is explicit and audited; no automatic fallback |

## Threat model (summary)

| Threat | Mitigation in place | Residual risk / to do |
|---|---|---|
| Prompt injection by a patient | Pattern screening before any model call; fixed policy prompt; tools are not model-controlled | Pattern lists are bypassable; add a model-based classifier and red-team regularly |
| Indirect injection via a document | Approval workflow + four-eyes rule; line-level stripping at retrieval | Review uploaded files; treat web ingestion (not built) with extra care |
| AI invents a price, hours or a booking | Prices only from approved catalogue rows; answers only from published text; bookings verified against the store before confirmation | Lexical retrieval can pick a related-but-wrong passage — keep documents short and specific; QA sampling |
| AI gives clinical advice | Clinical-question detection → decline + escalate; output filter | Keyword-based; **requires clinical review** of rules and wording |
| Missed emergency | Emergency patterns run first, on every message, even mid-flow | False negatives are possible; patterns are **defaults pending clinical approval**; publish emergency instructions through other channels too |
| Impersonation to see/cancel appointments | OTP session (5 min, 3 attempts, 3 sessions/hour, 15-min verified window); phone number alone is insufficient | Demo delivers the code via a mock outbox; production needs SMS/portal delivery to the **registered** number |
| Double booking / replayed webhook | Atomic capacity update, unique idempotency keys, webhook id ledger | Capacity/idempotency test is written but not yet executed; add a truly parallel test on PostgreSQL |
| AI and agent answer at once | Single `control` lock; AI re-checks after generation | — |
| Credential leak | Secrets only in environment; DB stores the env-var *name*; nothing secret returned by the API | Use a secret manager; rotate keys; never commit `.env` |
| Account takeover | scrypt hashing, password policy, lockout after 5 failures, audit of sign-ins | No MFA yet; JWT in sessionStorage is exposed to XSS — keep a strict CSP at Nginx |
| Malicious upload | Extension allow-list, 15 MB cap, content extracted to text (original file not stored or served) | No malware scanning hook yet |
| Abuse / cost exhaustion | Second injection attempt hands off; OTP rate limit | No general rate limiting — configure at Nginx / API gateway; add budgets |

## Not implemented yet

MFA, SSO/LDAP, CSRF tokens (not needed with bearer tokens), rate limiting, encryption-at-rest
configuration, backup encryption, data-retention jobs, consent records, malware scanning,
dependency scanning in CI, security alerting, network segmentation templates.

## Before any real patient data

1. Legal/privacy review: Cameroon personal-data and health-information requirements, cross-border
   transfers to the chosen cloud region, Meta WhatsApp Business policies, provider data-processing terms.
2. Clinical governance sign-off on emergency rules, emergency message, clinical-question handling
   and the escalation protocol (who is alerted, how fast, out of hours).
3. Change the seeded administrator password; set a random `JWT_SECRET` and a separate
   `MFA_ENCRYPTION_KEY`; `SEED_DEMO_DATA=false`.
4. TLS everywhere; database not reachable from the internet; least-privilege database user.
5. Decide retention periods for messages and audit logs and implement deletion.
6. Run the test suite, a penetration test and a prompt red-team exercise; record results.

## Two-step sign-in secrets and sessions

- Secrets are stored encrypted with `MFA_ENCRYPTION_KEY` (required in production, never in the database or Git).
- First deployment: set the key, back up, then `alembic upgrade head` (re-encrypts existing secrets; nobody re-enrols).
  Only after that may `JWT_SECRET` be changed.
- Rotation: set `MFA_ENCRYPTION_KEY=NEW,OLD`, restart, run `python -m scripts.rotate_secrets`, then remove `OLD`.
- Lost phone or key: after confirming identity, `python -m scripts.reset_mfa EMAIL` on the server (audited).
- A password change or reset ends that account's existing sessions.

Still open: sessions have no server-side sign-out list; the browser keeps the token in `sessionStorage`;
sign-in rate limits are held in memory and are per server process.
