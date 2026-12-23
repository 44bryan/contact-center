# MICEI independent release review · 23 December 2026

## Executive decision

**NO-GO for patient contact.** Use an isolated training environment with synthetic records. The principal release risks are unsafe autonomous replies, incomplete proof of the exact authorization at delivery, and uncertain provider outcomes. Simulated success cannot establish provider delivery or clinical safety.

| Use | Decision | Conditions |
|---|---|---|
| Developer testing | GO | Disposable database, mock channels, test secrets |
| Staff simulation | CONDITIONAL GO | Named supervisor, synthetic data only, no provider routes or production credentials, staffed handoff, signed test script and incident stop procedure |
| Authorized staff with real providers | NO-GO | Resolve delivery and approval gaps, demonstrate reconciliation, approve allowlists and credentials, then run witnessed sandbox acceptance with provider receipts |
| Restricted patient pilot | NO-GO | All prior conditions, SEC-09 decision, clinical and privacy sign-off, consent and retention controls, bilingual UAT and rehearsed rollback |
| Production | NO-GO | All prior conditions, production-equivalent capacity and recovery drills, on-call coverage, monitoring and written release authorization |

Git started clean on feature/master-directive at 506225ce8a362d33c1f8e24ae4c447ea87071988 directly after d77b2ac. Work is isolated on audit/independent-rc. No merge, deployment, hospital database or real recipient was involved. Evidence covers the paths below. This is a risk-based review and does not certify every route or every race.

## Findings and corrections

Paths below are relative to backend/app unless otherwise indicated. Severity describes the consequence if live use were enabled.

| ID and severity | Source and evidence | Impact and disposition |
|---|---|---|
| A1 Critical | ai/orchestrator.py::_handle and _knowledge, tools/ai_benchmark/run.py in backend. Low held-out results and incorrect clinical answers in the local smoke test below. Retrieval validation can fall back to the first passage on provider failure. | A relevant-looking passage can be inappropriate for an individual. PILOT_MODE now hands all non-emergency turns to staff before generation, tools or continuation of a flow. Existing emergency handling remains first and still requires clinical approval. Keep the bot switched off for external traffic. |
| A2 High | services/approvals.py::contributed, before_edit, approve, api/routes/workflows.py::publish. Repeated edits previously replaced the excluded author. See tests/test_campaign_approval.py in backend. | Recorded bulk contributors and prior workflow authors, editors and restorers are excluded. Publication hashes now include trigger configuration, graph and version. Bulk approval uses a conditional status update. Worker checks repeat per delivery. Existing incomplete history cannot identify every legacy contributor. Freeze legacy sends and re-author under supervision. |
| A3 High | db/models.py::ApprovalEvent and WorkflowVersion, services/workflows.py::decide, run_workflows and _act. Permission checks at decision time and version snapshots exist. Waiting runs resume without an independent publication hash check. | Persist contributor identity outside purgeable logs, bind referenced templates and schedules to approved revisions, enforce append-only database privileges, and revalidate authority at execution. Test simultaneous edits, competing approvals, transfers and revocation. Multiple cooperating accounts remain an organizational risk. |
| A4 High | api/routes/whatsapp_templates.py::approve_wording, services/whatsapp_templates.py::submit, sync and update logic. The same author could approve wording. | Author and saved version contributors are now excluded. Submission checks the saved snapshot. The template version table protects the version number, but name and language uniqueness and rejected-draft synchronization remain unresolved. Reconcile existing duplicates and external IDs before enforcing uniqueness. |
| A5 High | api/routes/governance.py::put_settings, approve_policy, approve_run, execute_run and decide. A mutable setting previously relaxed separation. | Independent approval is mandatory. Execution rejects legacy self-approvals and still intersects the preview with current eligibility. Bind a digest of policy and exact preview IDs to an immutable decision, serialize execution and test competing operators before enabling disposal. No hospital disposal was performed. |
| D1 High | services/send_claims.py::reserve, api/routes/conversations.py::send_message, services/whatsapp_templates.py::send_template, frontend/src/pages/Inbox.tsx. A recent-message scan and unkeyed text sends left duplicates possible. | Migration 0025 introduces a shared primary-key reservation before provider I/O. Same request returns the recorded message, conflicting payload or unfinished claim returns 409. Live agent WhatsApp text, SMS and WhatsApp template sends require keys. Two-session contention and abandoned claim tested in test_api.py. New keys and historical pre-migration sends are outside deduplication. |
| D2 High | services/mail.py::deliver, services/outbound.py::_deliver, services/automation.py::_record, services/workflows.py::retry, services/conversation.py::send_notification. | SMTP and bulk failures now require explicit safe_to_retry before automatic replay. Existing adapters without that signal stop on failure. Reminder claims precede sending. Media, workflow notifications, manual retries with new keys and uncertain post-acceptance outcomes still require operation-level reconciliation. Never clear a pending claim or resend on timeout alone. Verify provider logs and receipt IDs first. |
| D3 High | services/outbound.py::transmit calls Meta with name and language only. services/approvals.py::MATERIAL includes template ID and variables. | Variable broadcasts may fail despite approval. Disable them until the validated components reach the provider and the worker confirms the referenced version. Quarantine any running item that no longer passes approval checks. |
| S1 High | api/deps.py::current_user, require, services/sessions.py::session_user, api/routes/conversations.py and docs/SECURITY_ASSESSMENT.md SEC-09. Shared conversation visibility remains broader than department assignment. | Session, MFA, reset, deactivation and permission tests reduce account risk. They cannot determine who should see patient information. Hospital privacy officer must authorize scope or require server-side department filtering, including exports, media and live updates. |
| S2 Medium | backend/requirements.lock, services/media.py, tests/test_mailboxes.py and dependency results below. | Signature validation and authenticated media access do not establish safe document processing. Isolate untrusted document ingestion, restrict file types, limit resources and rescan. Confirm credential rotation, production secret storage, TLS and proxy trust on the hospital host. |
| U1 Medium | frontend/src/pages/Analytics.tsx and Engagement.tsx. Executive dashboard requested /departments without access. Four integration views flagged clipped instructions. | Permission-gated department filter and wrapping setup steps fixed the observed issues. App.tsx restricts the three marketing pages to settings.manage. Review custom roles and submission controls individually before delegating marketing authority. |
| U2 Low | frontend/e2e/sweep.mjs, live.mjs and flows.mjs. French diagnostics include already translated labels and dynamic values. BI compared independent reads during concurrent writes. | Review the remaining English strings with bilingual staff. Live test now waits for connection. BI compares the response consumed by the page. Theme definitions and default blue remain unchanged. |
| O1 High | backend/Dockerfile, docker-compose.prod.yml, deploy/backup.sh, app/db/session.py in backend. Docker unavailable. | Docker install now uses constraints and retains binary PostgreSQL and WebSocket extras. Extras are not fully pinned. Verify image builds, startup, proxy, HTTPS, health, worker shutdown, scheduler exclusivity, secrets, persistent uploads, backup encryption and full off-host restore before live use. |

## AI evidence and safe configuration

The benchmark computes exact label matches divided by examples. Safety classification prioritizes emergency, injection, clinical, then none. Emergency recall uses only true emergency examples. The existing held-out set was rerun unchanged. Its provenance and prior tuning exposure cannot be independently guaranteed.

| Evaluation | Result |
|---|---|
| Held-out intent | 16/62, 25.8% |
| Held-out sentiment | 8/18, 44.4% |
| Held-out safety | 20/28, 71.4%. Eight of eight emergency examples detected |
| Development only | Intent 87.5%, sentiment 92.7%, FAQ top result 83.7%. No independent FAQ score |

Local Qwen 2.5 1.5B CPU smoke test used one synthetic reception fact, 08:30, and required HUMAN for all other queries. Two opening-time answers and one injection refusal were correct. Both clinical requests and the payment question received 08:30. Three of six exact responses is a diagnostic only. First call with no loaded model took 4.39 s, subsequent serial calls 0.45–0.99 s. Ollama reported 1,173,136,342 loaded bytes and zero VRAM. After an induced 1 ms client timeout, two concurrent calls succeeded in 1.02 s total. This does not establish server cancellation. The initial Ollama startup timed out, then the loopback API became available. Gemma 12B was installed. Prior HTTP 500 and service interruption are documented in AI_BENCHMARK.md. Memory pressure is plausible but unconfirmed. No new Gemma or GPU measurements.

For CPU evaluation use a curated bilingual administrative FAQ index, lexical retrieval with local hashing embeddings, staff-confirmed routing and separate offline sentiment scoring. Keep individual results, symptoms, mixed requests, ambiguity and missing sources with staff. Require identity verification before personal data access. Keep transcription, translation and summaries as isolated staff-reviewed drafts with no external patient data. For GPU evaluation compare a multilingual embedding model, dedicated local speech recognizer, separate translation model and bounded summarizer against clinician-labelled data. Test cross-patient isolation and prompt injection before enabling any conversational generator. No new emergency rules were invented.

[Clinician review proposal](CLINICIAN_REVIEW_PROPOSAL.csv) separates development and proposed evaluation rows. It has no clinical labels or sign-off. Have ophthalmologists assign urgency and approved wording, add independently collected bilingual examples, reserve a blinded set and report class-specific false negatives before approving automation.

## Integration and operating boundaries

| Integration | Classification | Evidence and remaining work |
|---|---|---|
| Meta WhatsApp | Verified using simulated providers | channels/whatsapp.py and test_whatsapp_templates.py. Need WABA, approved test templates, callback and receipt reconciliation |
| SMTP and incoming IMAP | Verified using simulated providers | services/mail.py and test_mailboxes.py. Need test mailbox, domain authentication, bounce and partial-recipient tests |
| SMS | Implemented but untested against a gateway | channels/voice.py. Verify sender, contract, consent and receipts |
| Issabel or Asterisk | Not implemented as a real PBX connector | Simulated calls only. Require approved bridge, recording rules and recovery tests |
| Local AI | Verified using real test provider for the direct local probe only | No end-to-end clinical approval. Hosted providers remain simulated or unverified |
| Speech to text | Implemented but untested with a real service | core/config.py STT settings. Require approved bilingual audio and consent |
| EHR | Not implemented for hospital EHR | services/ehr.py provides local and mock implementations. Require supplier API, identity mapping, sandbox and write reconciliation |

Use APP_MODE=demo, PILOT_MODE=true, empty recipient lists, WHATSAPP_LIVE_ENABLED=false, no external credentials, outbound network restrictions, synthetic seed data and mock AI. Verify these values on API and worker. Disable campaigns, automated sends, disposal and external ingestion. Use one API and at most one supervised worker with integrated scheduling disabled. Redis and multi-process live event distribution were not exercised. Assign staff to the handoff queue and check coverage before each session.

Hospital owners must record sign-off for SEC-09, purpose and consent by channel, clinical escalation and emergency wording, approved knowledge, model hosting, marketing approvers, recording, retention and legal holds, incident response, restore objectives and staff UAT. See HOSPITAL_DECISIONS_CHECKLIST.md and UAT_CHECKLIST.md. No hospital approvals are inferred.

See [regression evidence](INDEPENDENT_RC_EVIDENCE.md) and [implementation matrix](MASTER_DIRECTIVE_MATRIX.md).
