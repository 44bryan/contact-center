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

No vulnerability was found that needed an immediate code fix, so **no application code was changed**.

## Findings

| ID | Severity | Description | Status |
|---|---|---|---|
| SEC-01 | Medium | Campaigns, newsletters and WhatsApp broadcasts can be written, submitted, approved and scheduled by one person (`settings.manage`). Knowledge and governance have a second-person rule; these do not. One stolen administrator account could message every patient once real sending is switched on. Test: `test_finding_sec01...` (expected failure). Not fixed: the rule would change the approval flow and existing tests rely on one person approving | Open, needs the hospital's decision |
| SEC-02 | Medium | A staff token cannot be revoked on its own. It lives 8 hours, is kept in the browser's `sessionStorage`, and ends only on password change, reset or deactivation. Sign-out is only client-side | Open (already in `docs/SECURITY.md`) |
| SEC-03 | Low | Sign-in limits are in memory, per server process, per source address. Behind a reverse proxy every user may share one address, so one attacker can lock out all sign-ins for a few minutes. The 423 "locked" answer also tells an attacker that an email address exists | Open |
| SEC-04 | Low | The live-feed WebSocket still accepts the token in the URL when no protocol is offered (older callers). URLs end up in proxy logs | Open, remove once all clients use the protocol form |
| SEC-05 | Low | Redaction masks phones, emails and runs of nine or more digits, and names only when the name is known. It does not recognise alphanumeric ID numbers or names mentioned by someone else | Open, accepted until a clinician and the data protection lead review |
| SEC-06 | Low | No malware scanning. Office files are opened by the extractors with only a 15 MB size cap; a decompression bomb inside a `.docx` or `.xlsx` was not tested | Open |
| SEC-07 | Low | No general rate limit on authenticated routes; only sign-in, website chat and OTP are limited | Open, do at Nginx or the gateway |
| SEC-08 | Low | Backend dependencies are version ranges with no lock file, and `pip-audit` is not installed, so the exact production versions are not reproducible or scanned | Open (see `docs/DEPENDENCY_AUDIT.md`) |
| SEC-09 | Info | Anyone with `conversations.view` (every agent) can read every conversation and contact; there is no per-agent or per-department limit. This is by design for a shared inbox | Accepted, hospital to confirm |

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
