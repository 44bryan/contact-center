# Gap analysis (generated from the matrix)

## P0
- R-167 Hospital services and pricing: Preparation instructions [PARTIAL]. Draft written; clinician approval pending. Fix: Clinician approval. Depends on: Clinician
- R-351 AI healthcare safety and governance: Multi-intent messages (symptoms + location + prices) [PARTIAL]. Rule-based handling tested; real-model behaviour not evaluated. Fix: Evaluate on the live model. Depends on: Groq key
- R-352 AI healthcare safety and governance: Clinician approval of wording [BLOCKED]. Pending. Fix: Clinician sign-off. Depends on: Clinician

## P1
- R-008 Executive dashboard: Missed and answered calls [MOCK ONLY]. Call records come from the simulated voice layer. Fix: Connect telephony. Depends on: PBX access
- R-019 Omnichannel unified inbox: WhatsApp, email, SMS, website chat and telephone records [PARTIAL]. Only simulated delivery exercised; telephone records are simulated. Fix: Live test per channel. Depends on: Credentials
- R-092 RAG and knowledge base: Retrieval quality [PARTIAL]. Tested on small corpora; real content not loaded yet. Fix: Evaluate with hospital content. Depends on: Content
- R-103 WhatsApp Business integration: Approved templates [PARTIAL]. Local template management verified; approval at Meta unverified. Fix: Approve in Meta. Depends on: Meta
- R-130 Appointment management: EHR synchronisation [BLOCKED]. No EHR connector. Fix: Build connector. Depends on: EHR API specs
- R-158 Patient and contact management: Privacy and deletion procedures [PARTIAL]. Retention policies exist; legal review pending. Fix: Data-protection review. Depends on: Hospital approval
- R-171 AI voice contact centre: Issabel/Asterisk architecture [MISSING]. No integration code. Fix: Build ARI/AGI bridge. Depends on: PBX access
- R-180 AI voice contact centre: Call history [MOCK ONLY]. Records exist but are simulated. Fix: to be defined. Depends on: PBX
- R-330 Cybersecurity, privacy and auditing: Retention [PARTIAL]. Policies exist; legal review pending. Fix: to be defined. Depends on: Hospital approval
- R-331 Cybersecurity, privacy and auditing: Deletion [PARTIAL]. Legal review pending. Fix: to be defined. Depends on: Hospital approval
- R-335 Cybersecurity, privacy and auditing: Data leakage through AI [PARTIAL]. Names masked before model calls; external model use needs hospital authorisation. Fix: to be defined. Depends on: Authorisation
- R-348 AI healthcare safety and governance: Response evaluation [PARTIAL]. Feedback buttons; no scored benchmark on the live model. Fix: to be defined. Depends on: nothing external
- R-417 Campaigns and WhatsApp broadcasts: Live sending verified [BLOCKED]. Simulated only. Fix: Live test. Depends on: Meta/SMTP
- R-461 Surgery status tracker: Automatic sending [PARTIAL]. Off by default; live templates unapproved. Fix: to be defined. Depends on: Meta

## P2
- R-014 Executive dashboard: Cost monitoring [PARTIAL]. Estimated from unit prices, not invoices. Fix: Reconcile with invoices. Depends on: Provider billing
- R-021 Omnichannel unified inbox: Real-time message delivery [PARTIAL]. WebSocket tested locally; live channels unverified. Fix: Live test. Depends on: Meta
- R-033 Omnichannel unified inbox: Failed-message retry [PARTIAL]. Retry logic covered for bulk sends; manual retry of one failed chat message not separately tested. Fix: Add test. Depends on: nothing external
- R-045 AI agent management studio: Knowledge base assignment [PARTIAL]. All agents share one approved knowledge base; no per-agent assignment. Fix: Add per-agent document sets. Depends on: nothing external
- R-058 AI model and provider management: Google Vertex AI / Gemini [NOT TESTED]. Gemini API supported; Vertex AI project auth not separately tested. Fix: Live test. Depends on: GCP credentials
- R-067 AI model and provider management: Provider fallback [PARTIAL]. A failure hands the chat to staff; no second-provider failover. Fix: Add secondary provider. Depends on: nothing external
- R-070 AI model and provider management: Rate limiting [PARTIAL]. Reply limits per conversation, no provider-side limiter. Fix: to be defined. Depends on: nothing external
- R-072 AI model and provider management: Cost tracking [PARTIAL]. Estimated from unit prices. Fix: Reconcile. Depends on: nothing external
- R-076 RAG and knowledge base: OCR [MISSING]. Scanned documents cannot be read. Fix: Add OCR step. Depends on: nothing external
- R-079 RAG and knowledge base: Embedding generation [PARTIAL]. Hashing embedder, not a neural model. Fix: Use real embeddings. Depends on: Embedding provider
- R-080 RAG and knowledge base: Vector search [PARTIAL]. Works on hashed vectors. Fix: to be defined. Depends on: nothing external
- R-083 RAG and knowledge base: Reranking [MISSING]. No reranker. Fix: Add reranker. Depends on: nothing external
- R-164 Hospital services and pricing: Insurance information [PARTIAL]. Only example text exists. Fix: Replace with real text. Depends on: Hospital content
- R-229 Complaints, tickets and feedback: Patient notifications [PARTIAL]. Simulated sending only. Fix: to be defined. Depends on: Live sending
- R-250 Communication automation: Scheduled timing in production [NOT TESTED]. Not observed over time on Render. Fix: Pilot. Depends on: nothing external
- R-251 Website chat and patient portal: Embeddable chatbot [NOT TESTED]. No dedicated functional test located; only the access matrix and the page sweep touch it. Fix: Add widget end-to-end test. Depends on: nothing external
- R-252 Website chat and patient portal: Mobile responsiveness [NOT TESTED]. No dedicated functional test located; only the access matrix and the page sweep touch it. Fix: Add widget end-to-end test. Depends on: nothing external
- R-253 Website chat and patient portal: English and French [NOT TESTED]. No dedicated functional test located; only the access matrix and the page sweep touch it. Fix: Add widget end-to-end test. Depends on: nothing external
- R-254 Website chat and patient portal: AI responses [NOT TESTED]. No dedicated functional test located; only the access matrix and the page sweep touch it. Fix: Add widget end-to-end test. Depends on: nothing external
- R-255 Website chat and patient portal: Human transfer [NOT TESTED]. No dedicated functional test located; only the access matrix and the page sweep touch it. Fix: Add widget end-to-end test. Depends on: nothing external
- R-256 Website chat and patient portal: Integration configuration [NOT TESTED]. No dedicated functional test located; only the access matrix and the page sweep touch it. Fix: Add widget end-to-end test. Depends on: nothing external
- R-258 Website chat and patient portal: Portal authentication [MISSING]. No authenticated patient portal. Fix: Build portal. Depends on: nothing external
- R-262 Website chat and patient portal: Session security [NOT TESTED]. No dedicated functional test located; only the access matrix and the page sweep touch it. Fix: Add widget end-to-end test. Depends on: nothing external
- R-263 Website chat and patient portal: Abuse protection [NOT TESTED]. No dedicated functional test located; only the access matrix and the page sweep touch it. Fix: Add widget end-to-end test. Depends on: nothing external
- R-277 Reporting and BI: Financial reports [PARTIAL]. Estimated costs only. Fix: to be defined. Depends on: nothing external
- R-282 Reporting and BI: Scheduled reports [PARTIAL]. Morning briefing only. Fix: to be defined. Depends on: nothing external
- R-284 Reporting and BI: Every KPI recomputed independently [PARTIAL]. Dashboard totals recounted with plain SQL and match; other reports not yet recounted. Fix: Extend the recount to other reports. Depends on: nothing external
- R-300 FinOps and AI cost management: Estimated versus actual [PARTIAL]. No invoice import. Fix: to be defined. Depends on: Billing data
- R-307 User management and access control: Department restrictions [PARTIAL]. Patient scope exists; department-level data limits partial. Fix: to be defined. Depends on: nothing external
- R-321 Cybersecurity, privacy and auditing: Rate limiting [PARTIAL]. Login and some routes. Fix: to be defined. Depends on: nothing external
- R-323 Cybersecurity, privacy and auditing: Encryption [PARTIAL]. Backups and secrets encrypted; database encryption is the host's. Fix: to be defined. Depends on: nothing external
- R-327 Cybersecurity, privacy and auditing: Dependency vulnerabilities [PARTIAL]. Audit document, no continuous scan. Fix: Add CI scan. Depends on: nothing external
- R-329 Cybersecurity, privacy and auditing: Audit trail integrity [PARTIAL]. No tamper-proofing beyond permissions. Fix: to be defined. Depends on: nothing external
- R-362 System monitoring and health: Failure alerts [PARTIAL]. In-app only; no external alerting. Fix: to be defined. Depends on: nothing external
- R-367 Backup and disaster recovery: File backups [PARTIAL]. Database only. Fix: to be defined. Depends on: nothing external
- R-372 Backup and disaster recovery: Restore functionality [PARTIAL]. Restore into an isolated scratch database exists and is tested; restoring over the live database is deliberately not offered. Fix: Document the manual recovery steps. Depends on: nothing external
- R-373 Backup and disaster recovery: Disaster recovery procedures [PARTIAL]. Deployment documents only. Fix: to be defined. Depends on: nothing external
- R-397 Email management: Live mailbox verified [BLOCKED]. Not exercised by this audit. Fix: Live test. Depends on: SMTP/IMAP
- R-462 Surgery status tracker: Live EHR source [BLOCKED]. Excel is the source. Fix: to be defined. Depends on: EHR API specs

## P3
- R-034 Omnichannel unified inbox: Draft preservation [NOT TESTED]. No dedicated test. Fix: Add browser test. Depends on: nothing external
- R-039 AI agent management studio: Create, modify and delete agents [PARTIAL]. Agents can be edited; deletion is not offered by design (deactivate). Fix: Document. Depends on: nothing external
- R-053 AI agent management studio: Agent performance analytics [PARTIAL]. Usage and feedback only. Fix: Add quality trends. Depends on: nothing external
- R-065 AI model and provider management: Model discovery and selection [PARTIAL]. Curated lists, not live discovery. Fix: to be defined. Depends on: nothing external
- R-102 WhatsApp Business integration: Interactive buttons [NOT TESTED]. Not exercised. Fix: to be defined. Depends on: nothing external
- R-119 Appointment management: Specialist schedules [PARTIAL]. Specialist is a text field on slots. Fix: to be defined. Depends on: nothing external
- R-125 Appointment management: Fast Track/Express consultations [PARTIAL]. A price category, not a separate schedule. Fix: to be defined. Depends on: nothing external
- R-126 Appointment management: VIP consultations [PARTIAL]. Price category and VIP flag for patients. Fix: to be defined. Depends on: nothing external
- R-127 Appointment management: Outreach appointments [PARTIAL]. Outreach events are separate from slots. Fix: to be defined. Depends on: nothing external
- R-163 Hospital services and pricing: Service descriptions [PARTIAL]. Names only; descriptions come from documents. Fix: to be defined. Depends on: nothing external
- R-166 Hospital services and pricing: Specialist availability [PARTIAL]. Specialist is a text label on slots. Fix: to be defined. Depends on: nothing external
- R-202 Human agent workspace: Supervisor assistance [PARTIAL]. Supervisors can take over; no live coaching. Fix: to be defined. Depends on: nothing external
- R-205 Intelligent routing and escalation: Skill routing [PARTIAL]. Department and language only. Fix: to be defined. Depends on: nothing external
- R-225 Complaints, tickets and feedback: Attachments [NOT TESTED]. Not separately tested. Fix: to be defined. Depends on: nothing external
- R-249 Communication automation: External automation integrations [MISSING]. No n8n or outbound webhook connector. Fix: to be defined. Depends on: nothing external
- R-272 Reporting and BI: AI quality [PARTIAL]. Feedback buttons and QA scores. Fix: to be defined. Depends on: nothing external
- R-278 Reporting and BI: Technical reliability reports [PARTIAL]. Health page only. Fix: to be defined. Depends on: nothing external
- R-287 FinOps and AI cost management: Embedding costs [PARTIAL]. Hash embedder has no cost. Fix: to be defined. Depends on: nothing external
- R-290 FinOps and AI cost management: Voice processing costs [MOCK ONLY]. No real voice usage. Fix: to be defined. Depends on: nothing external
- R-360 System monitoring and health: Latency [PARTIAL]. AI latency only. Fix: to be defined. Depends on: nothing external
- R-361 System monitoring and health: Resource consumption [MISSING]. No CPU or memory metrics. Fix: to be defined. Depends on: nothing external
- R-364 System monitoring and health: Queue monitoring [PARTIAL]. Bulk send counts only. Fix: to be defined. Depends on: nothing external
- R-368 Backup and disaster recovery: Configuration backups [PARTIAL]. Settings live inside the database. Fix: to be defined. Depends on: nothing external
- R-418 Sentiment analysis: Classification [PARTIAL]. Heuristic word lists, not a trained model. Fix: Train or adopt a model. Depends on: nothing external
- R-450 Visual workflow builder: Branching [PARTIAL]. Linear steps with conditions. Fix: to be defined. Depends on: nothing external
