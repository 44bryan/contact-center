# Security assessment (backend, by direct requests)

Date: 2026-12-22. Branch `feature/master-directive`. This is an internal review, not a penetration test by an outside party.

## Scope

The FastAPI backend: sign-in and sessions, role checks on every route, account administration, uploads and media,
secret handling, the WhatsApp webhook, the public website chat, prompt injection and knowledge retrieval, and leakage
between patients. Not covered: the browser app, the database server, the network, Nginx, the hosting platform, and the
real WhatsApp, email, SMS and AI providers (none is connected in the test setup).

## Method

1. Read `core/security.py`, `api/deps.py`, `main.py`, every route file, `ai/guardrails.py`, the retrieval code,
   the webhook and its signature check, `docs/SECURITY.md` and `docs/PERMISSIONS.md`.
2. Wrote `backend/tests/test_security_matrix.py`. It sends real HTTP requests to the application with the
   test client. The route list and each route's required permissions are read from the running application, not typed
   by hand, so a new route that forgets its permission check is caught.
3. Ran only that file: `34 passed, 1 xfailed, 0 failed` (about 20 seconds). The one `xfailed` is finding SEC-01 below,
   recorded as a test that is expected to fail until the code is fixed. The rest of the suite was not run for this review.

## What was tested and the result

| Area | What was done | Result |
|---|---|---|
| Anonymous access | Every route (about 300) called with no token | All refuse (401) except an explicit list of 12 public routes, each justified in the test. The list is checked both ways: the code's own view of which routes need no sign-in must equal the list |
| Role matrix | For four roles (Read-only Executive, Auditor, Contact Centre Agent, Knowledge Base Manager) every route whose permissions the role lacks was called | All refuse (403), over 100 routes per role. Expectations come from `DEFAULT_ROLES`, not from guesses |
| Named admin routes | users, roles, settings, AI providers and tasks, integration test, governance, backups, audit, kill switch | 403 for Executive and Agent; the Auditor can read the audit log and write nothing |
| Writes behind a "view" permission | Listed all routes that change data but ask only for a view right | Exactly five, all justified (they check the real right inside, or are reads). The test fails if a sixth appears |
| Escalation | Agent grants itself a role, edits others, creates users or roles, resets a password; IT Administrator tries to create or edit a Super Administrator, create a role, raise itself | All refused. Extra fields on self-service calls are ignored |
| Ownership | Another user's notifications; another user's email drafts, threads and attachments | Not visible, not changeable (404) |
| Sessions | Deactivated user; role change; password change; administrator reset; tampered, expired, wrong-key, no-mark, chat and unsubscribe tokens; `alg=none` | A deactivated account stops at once. A role change applies on the next request. A password change or reset ends every earlier session of that account (as `docs/SECURITY.md` promises). A reset forces a new password before anything else works. All forged tokens are refused |
| Lockout and rate limit | Five wrong passwords; 14 attempts from one address | Account locks (423) even for the right password; the address is limited (429) after 10 failures. Unknown and known accounts give the same 401 body |
| Uploads | Executable, HTML, empty, oversize, traversal names (`../../`, `..\\`) on conversation media, knowledge upload and email attachments | Wrong types and sizes refused; names are cleaned; HTML is only kept as an inert text download; files are served as attachments, not sniffed, to signed-in staff with the right permission |
| Secrets | Seeded environment secrets, a provider key, an MFA secret; then every parameterless JSON GET (about 90) was scanned as the administrator | No secret, hash, `scrypt$`, JWT key or MFA secret appears in any body or in the audit log. Providers and integrations show only "present". A provider cannot be pointed at a server secret such as `JWT_SECRET` |
| WhatsApp webhook | No, empty, malformed, wrong-key and wrong-body signatures; correct signature; replay three times; bad JSON; no secret configured | All bad signatures 401; correct one accepted; a replay is processed once; no configured secret gives 503, never "accept" |
| Prompt injection | Eight attacks (English, French, SQL, fake tags) from patient B after patient A existed | No reply or stored outbound message contained A's name or phone number |
| Guardrails | Injection, emergency and clinical patterns, redaction, name masking, document line stripping, answer checks | Work as promised for phones, emails and long digit runs |
| Retrieval | Documents in draft, review, approved, published, internal, restricted, archived and expired states | Only published, unexpired, public documents are returned to the assistant; internal only on request by staff; restricted never. Editing a published document returns it to draft. The author cannot approve their own knowledge document |
| Cross-patient | Two website-chat visitors; internal note; forged chat token; chat token used as a staff token | Each visitor sees only their own thread, never notes or staff names; forged and cross-use tokens refused |
| Contacts | Contact detail, profile, subscription, directory | 401 without a token, 403 without `contacts.view` |
| Public unsubscribe | Forged, unsigned and script-bearing tokens | Refused; nothing reflected; consent unchanged |
| Other | Production mode closes the simulators; WebSocket needs a valid token; CORS refuses unknown origins; security headers present | Pass |

Phase 3 changed no application code. Phase 4 remediated SEC-01 to SEC-08 (see the register below).

## Findings

| ID | Severity | Description | Status |
|---|---|---|---|
| SEC-01 | Medium | ~~One person could write, submit, approve and schedule a bulk message.~~ **Remediated in code.** Two-person approval is enforced by the server (`app/services/approvals.py`) for campaigns, newsletters and WhatsApp broadcasts: the author or submitter can never review, approve or reject; only roles in the `campaign_approval` setting (changed by a Super Administrator only) may; any change to content, audience or delivery settings clears every approval; scheduling needs a current approval; the worker re-checks it just before sending. Former expected-failure test is now `test_sec01_the_author_of_a_campaign_cannot_approve_it_alone` (passing), plus `tests/test_campaign_approval.py`. | Closed in code; simulated verification only. Who may approve is a hospital decision |
| SEC-02 | Medium | ~~A staff token cannot be revoked (8 hours).~~ **Remediated in code.** Access tokens now live 15 minutes (`JWT_TTL_MINUTES`) and name a server-side session (`sessions` table). Every request reads the session row, so sign-out, sign-out everywhere, an administrator's forced sign-out, deactivation, password change or reset, a role change, enabling or disabling two-step sign-in (other devices) and a change to a system role's permissions end the session at once in every API process and the worker. Absolute life 8 hours and idle timeout 30 minutes, both editable (Settings, System). The refresh token is opaque, stored only as a sha256 hash, kept in an httpOnly, SameSite=Strict cookie limited to `/api/v1/auth`, replaced on each use; showing a replaced token again ends the whole session (`session.refresh_reuse`). Evidence: `tests/test_sessions.py` (19 tests), `tests/test_security_matrix.py`. Residual: an access token that was already stolen still works for up to 15 minutes only if its session is not revoked (revocation is immediate); two tabs refreshing within 10 seconds are tolerated, so a thief who replays a token inside that window is not detected (and gets an access token only); the 10-second grace and `Secure` cookie flag (set only when `PUBLIC_BASE_URL` is https) must be confirmed in the real deployment behind the hospital proxy; no editing of role permissions exists in the product, so that trigger is exercised at start-up and by `revoke_role`, not from a screen | Closed in code, simulated verification only |
| SEC-03 | Low | ~~In-memory limits, and a 423 answer that reveals the account.~~ **Remediated in code.** Failed sign-ins are stored in `login_attempts` (hashed keys, no email or address in clear): 10 per address per 5 minutes (429) and 5 per account per 15 minutes, shared by every process and surviving restarts. A locked account, an unknown address and a wrong password now give the identical 401 `Invalid email or password`; the audit trail records `auth.login_blocked`. Unknown addresses are throttled the same way. Evidence: `test_lockout_is_stored_in_the_database_and_looks_like_a_wrong_password`, `test_the_address_limit_is_stored_in_the_database_too`. Residual: behind a reverse proxy every user still appears to come from the proxy's address unless the server is started with trusted proxy headers (uvicorn `--proxy-headers --forwarded-allow-ips`), so one attacker can still lock out the address-level limit for 5 minutes; the 429 answer reveals the address limit by design | Closed in code, deployment setting to confirm |
| SEC-04 | Low | ~~The live-feed WebSocket accepts the token in the URL.~~ **Remediated in code.** `/ws` accepts only a one-time ticket from `POST /auth/ws-ticket` (30 seconds, single use, bound to the session, stored hashed, redeemed with an atomic update so it is single use across processes), offered as the subprotocol pair. The query string and the access token are refused (close code 4401). Open sockets re-check the session in the database every 5 seconds and close when it is revoked, expired or idle. Evidence: `test_a_websocket_ticket_is_single_use_short_lived_and_needs_a_sign_in`, `test_a_revoked_session_cannot_use_a_ticket_and_its_open_socket_closes`, `test_websocket_protocol`. Residual: a socket can stay open up to 5 seconds after revocation; the ticket appears in the `Sec-WebSocket-Protocol` header, which proxies may log, but it is already spent | Closed in code, simulated verification only |
| SEC-05 | Low | Redaction missed alphanumeric identity and record numbers. **Remediated:** labelled IDs (passport, CNI, dossier, insurance) and bare mixed letter-digit runs are now masked as `[id]` (`app/ai/guardrails.py`). Names mentioned by someone else are still not recognised | Closed for ID numbers (`tests/test_security_remediation.py`). Residual: free-text names; clinician and data protection review |
| SEC-06 | Low | Office files were opened with only a size cap. **Remediated:** `.docx/.xlsx/.pptx` are checked before any library opens them (2000 parts, 150 MB unpacked, 200x ratio) so a decompression bomb is refused with a clear message. **Not done:** malware scanning; needs a scanner (for example ClamAV) the hospital must supply | Bomb guard closed (tested). Malware scanning open: external requirement |
| SEC-07 | Low | No general rate limit. **Remediated:** per-person limit on every `/api/v1` route (`app/core/ratelimit.py`, `API_RATE_LIMIT_PER_MINUTE`, default 600, answers 429 with Retry-After; health, webhooks and the socket exempt). Counted per process; the proxy must add the shared per-address limit | Closed in code; residual: multi-worker ceiling, set at the reverse proxy |
| SEC-08 | Low | Dependencies unpinned and unscanned. **Remediated:** `backend/requirements.lock` pins the 52 runtime packages and `pip-audit` was run: 1 finding left, Pillow 13.0.0 (CVE-2026-137940), a transitive dependency of the Office readers with **no fixed version published yet**; the app does not import Pillow directly. `pip` itself had two advisories (tool, not shipped) | Closed except Pillow: re-scan before release and upgrade when a fix exists (see `docs/DEPENDENCY_AUDIT.md`) |
| SEC-09 | Info | Anyone with `conversations.view` can read every conversation and contact. By design for a shared inbox; PHI is limited in dashboards. Per-department visibility would change daily work | Accepted by design; **hospital decision required** (see the decisions checklist) |

## Residual risks

- **Two-step sign-in (MFA):** built (authenticator codes, secrets encrypted with `MFA_ENCRYPTION_KEY`) but optional per account. Nothing forces it for administrators.
- **Secrets:** read from the environment only, never stored or returned. In production the server refuses to start with the development JWT key, without `MFA_ENCRYPTION_KEY`, or with demo data on. A secret manager and key rotation are the hospital's operational task.
- **Tenant isolation:** the system is single tenant by design. All staff share one database. There is no separation between hospitals or departments beyond role permissions (and mailbox department rules for email).
- **Rate limiting:** see SEC-03 and SEC-07.
- **Audit log integrity:** records are written for sign-ins, account changes, approvals, exports and more, and passwords never appear. They are ordinary database rows: nothing stops a database administrator editing or deleting them, and there is no tamper-evident chain or external copy.
- **Backups:** created encrypted (Fernet key `BACKUP_KEY`) and verifiable from the Settings routes. Not tested here: restore, off-server copy, and key custody.
- **Not covered:** transport security (TLS), HTTP security headers at the proxy, a content security policy for the browser app, database access rights, operating-system hardening.

## What needs the hospital's decision

1. SEC-01: should a second person approve every message sent to many patients? Recommended yes.
2. Should MFA be mandatory for administrators and anyone who can approve or export?
3. Session length (now 8 hours) and whether a server-side sign-out list is wanted.
4. Whether agents should see all conversations or only their own department's (SEC-09).
5. Retention periods for messages and audit logs, and who may delete them.
6. Where the reverse proxy sits and who sets request limits, TLS and security headers.
7. Who owns an outside penetration test before real patient data is loaded.


## Phase 4 remediation register

| ID | Severity | Component | Root cause | Remediation | Test evidence | Verification | Residual risk |
|---|---|---|---|---|---|---|---|
| SEC-01 | Medium | campaigns, newsletters, broadcasts, workflows | No second-person rule on bulk messaging | `services/approvals.py`; routes in `routes/campaigns.py`; worker check in `services/outbound.py::_start`; workflow publish rule | `test_campaign_approval.py` (24), `test_security_matrix.py::test_sec01…` | Simulated (SQLite; PostgreSQL run at final regression) | Role mapping for the Directors is a hospital decision; routine reminders are exempt by design |
| SEC-02 | Medium | auth | Token could not be revoked | Server-side sessions, 15-minute access tokens, rotating refresh | `test_sessions.py` (19) | Simulated | Cookie `Secure` only with HTTPS; role edit screen absent |
| SEC-03 | Low | auth | In-memory throttle, revealing 423 | `login_attempts` table, uniform 401 | `test_sessions.py` | Simulated | Proxy address headers must be trusted in deployment |
| SEC-04 | Low | websocket | Token in URL | One-time ticket | `test_sessions.py`, `test_api.py::test_websocket_protocol` | Simulated | None known |
| SEC-05 | Low | AI redaction | Pattern list too narrow | ID patterns | `test_security_remediation.py` | Simulated | Names in free text |
| SEC-06 | Low | knowledge upload | No archive limits | `check_archive` | `test_security_remediation.py` | Simulated | No malware scanner |
| SEC-07 | Low | API | No general limit | `core/ratelimit.py` | `test_security_remediation.py::test_sec07…` | Simulated | Per-process count |
| SEC-08 | Low | dependencies | No pins or scan | `requirements.lock`, `pip-audit` | audit output above | Real scan | Pillow advisory unfixed upstream |
| SEC-09 | Info | permissions | Shared inbox by design | Documented | n/a | n/a | Hospital decision |

No `xfail` was removed silently: the only expected failure (SEC-01) became a passing regression test.


## Phase 4 independent review (three reviewers, findings validated by reading the code)

Reviewers covered (1) approvals, sessions and bulk sending, (2) deployment, pilot mode and dependencies, (3) AI safety and the frontend. Nothing below was accepted without checking the code.

| Finding | Severity | Outcome |
|---|---|---|
| The last person to edit a draft could approve it | High | **Fixed.** `last_edited_by` on campaigns, newsletters, broadcasts (migration 0024); the editor is excluded from review and approval; test `test_someone_who_edited_the_draft_can_never_approve_it` |
| A broadcast on a paused or rejected template could be approved and sent | High | **Fixed.** Template usability is checked at submit, approve and schedule; test added |
| Staff e-mail ignored pilot mode | High | **Fixed.** `mail.smtp_send` checks every recipient; test added |
| Rate limit bypassed with junk tokens | Medium | **Fixed.** A per-address bucket (5x the per-person limit) is applied as well; test added |
| Bulk SMS path would crash (`send` does not exist) | Medium | **Fixed** (`send_text`) |
| Refresh-token rotation not atomic (two requests could both rotate) | Medium | **Fixed.** Compare-and-swap UPDATE; the loser falls back to the grace window |
| Request limit written as `BaseHTTPMiddleware` (extra task per request, load failures) | Medium | **Fixed.** Plain ASGI middleware |
| Compose backup wrote straight to the final file name and pruned dumps | Medium | **Fixed.** Written as `.partial`, renamed on success, never deletes |
| Workflow publish rule can be gamed by alternating editors | Medium | **Open.** Needs a per-version author set; the publish role check and creator/last-editor exclusion remain |
| Lock-out lets an attacker lock a known account for the lockout window | Low | **Accepted.** Trade-off of any lock-out; per-address and per-account limits both apply; the hospital may prefer progressive delay |
| Concurrent send of a WhatsApp template could double-send; no unique (name, language) | Low | **Open.** Needs a unique idempotency index and a unique constraint |
| Template sync can revert an edited rejected draft; cancel is not an approval event; migration 0021 keeps old approver columns | Low | **Open** (documented) |
| Dockerfile installs `requirements.txt`, not the lock file; worker has no SIGTERM handler | Low | **Open** |
| Emergency, clinical and injection patterns: missing word boundaries ("help me", "replacement", "white", "blood pressure", "flash"), missed phrasings, upper-case Œ and typographic apostrophes not normalised, one custom pattern replaced all defaults | High (safety) | **Fixed** (boundaries, new phrasings, normalisation, defaults always run). The screen remains a keyword safety net: see `AI_BENCHMARK.md` for the honest held-out numbers |
| Published safety numbers were circular (patterns written from the test sentences) | High (honesty) | **Fixed in the documents**: only held-out numbers are quoted as estimates |
| Labelled-ID redaction masked ordinary words ("insurance coverage") | Low | **Fixed** (the value must contain a digit) |
| Sentiment lexicon: prefix matches ("message", "later", "lentilles"), politeness scored as praise, positive phrases ignored | Medium | **Fixed** (exact words, politeness weight lowered, positive phrases read) |
| Names reach an external model unmasked in the sentiment path; the task model setting is ignored by the chatbot | Medium | **Open** (external AI is off by default and needs hospital authorisation) |
| Frontend: broadcasts sharing a template could not be reviewed; newsletter progress bar off by one; WhatsApp the default channel | Medium | **Fixed** |
| Frontend: buttons shown that the server will refuse; no two-person rule on template wording; some French strings missing | Medium / Low | French strings **fixed**; the other two **open** |
