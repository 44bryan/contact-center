"""Builds the requirements traceability matrix, the module completion summary and the gap analysis.
Requirements come from the audit brief. Status is the auditor's judgement from tests and code inspection (see 00_EXECUTIVE_AUDIT_SUMMARY.md for the limits)."""
import csv
import collections
import pathlib

V, P, N, M, MO, B, NT = "VERIFIED", "PARTIAL", "NON-FUNCTIONAL", "MISSING", "MOCK ONLY", "BLOCKED", "NOT TESTED"
# module: (name, frontend, backend, model, permission, base status, evidence, [requirements], {substring: (status, problem, severity, action, dependency)})
MODS = [
    ("Executive dashboard", "/ (Analytics.tsx)", "api/routes/analytics.py", "Conversation, Message, Appointment, Ticket, SurveyResponse", "dashboard.view", V, "test_api, test_bi_audit, test_release_controls; browser sweep 252 views",
     ["Real-time and historical statistics", "Total conversations", "AI-handled versus human-handled", "Response and resolution times", "Patient satisfaction", "Average handling time", "First-contact resolution",
      "Missed and answered calls", "Appointment statistics", "Complaint statistics", "Agent productivity", "Department performance", "SLA compliance", "Cost monitoring", "Date-range filters",
      "Interactive charts and drill-down", "Period-over-period comparisons", "Report exports"],
     {"Missed and answered calls": (MO, "Call records come from the simulated voice layer", "P1", "Connect telephony", "PBX access"),
      "Cost monitoring": (P, "Estimated from unit prices, not invoices", "P2", "Reconcile with invoices", "Provider billing")}),
    ("Omnichannel unified inbox", "/inbox (Inbox.tsx)", "api/routes/conversations.py, services/conversation.py", "Conversation, Message, MessageMedia", "conversations.view/reply", V, "test_core, test_chat_state, test_chat_shares, test_inbox_filters, test_media; e2e chats/shares/media",
     ["WhatsApp, email, SMS, website chat and telephone records", "Conversation creation and history", "Real-time message delivery", "Incoming and outgoing messages", "Attachments, images, documents and voice notes",
      "Search and filtering", "Tags and priorities", "Internal notes", "Saved replies and templates", "Agent and department assignment", "AI-to-human handover", "Human-to-AI handover",
      "Resolution, closure and reopening", "Message delivery statuses", "Failed-message retry", "Draft preservation", "Unread counters", "Concurrent agent handling", "Prevention of duplicate responses", "Prevention of AI and human conflicts"],
     {"WhatsApp, email, SMS": (P, "Only simulated delivery exercised; telephone records are simulated", "P1", "Live test per channel", "Credentials"),
      "Real-time message delivery": (P, "WebSocket tested locally; live channels unverified", "P2", "Live test", "Meta"),
      "Failed-message retry": (P, "Retry logic covered for bulk sends; manual retry of one failed chat message not separately tested", "P2", "Add test", ""),
      "Draft preservation": (NT, "No dedicated test", "P3", "Add browser test", "")}),
    ("AI agent management studio", "/agents (AI.tsx)", "api/routes/ai.py, ai/orchestrator.py", "AIAgent, PromptVersion", "ai.manage", V, "test_ai_control, test_ai_quick, test_core, test_core_v2",
     ["Create, modify and delete agents", "Specialised agents", "System instructions", "Prompt versioning", "Model selection", "Temperature and token settings", "Knowledge base assignment", "Authorised tool assignment",
      "Conversation memory", "Language settings", "Agent availability", "Escalation policies", "Safety guardrails", "Testing playground", "Agent performance analytics", "Central orchestration", "Intelligent agent routing"],
     {"Knowledge base assignment": (P, "All agents share one approved knowledge base; no per-agent assignment", "P2", "Add per-agent document sets", ""),
      "Agent performance analytics": (P, "Usage and feedback only", "P3", "Add quality trends", ""),
      "Create, modify and delete": (P, "Agents can be edited; deletion is not offered by design (deactivate)", "P3", "Document", "")}),
    ("AI model and provider management", "/providers (AI.tsx)", "ai/providers/*, api/routes/ai.py", "AIProviderConfig, AIUsageRecord", "ai.manage", NT, "Adapters in ai/providers/real.py; only the mock is exercised by tests",
     ["AWS Bedrock", "Microsoft Azure AI", "Google Vertex AI / Gemini", "OpenAI", "Anthropic", "Ollama and local models", "OpenAI-compatible providers", "Configurable endpoints", "Provider connection testing",
      "Model discovery and selection", "Secure API key storage", "Provider fallback", "Usage tracking", "Error handling", "Rate limiting", "Timeouts", "Cost tracking", "Model-specific capabilities"],
     {"Secure API key storage": (V, "", "", "", ""), "Usage tracking": (V, "", "", "", ""), "Error handling": (V, "", "", "", ""), "Timeouts": (V, "", "", "", ""),
      "Cost tracking": (P, "Estimated from unit prices", "P2", "Reconcile", ""),
      "Provider fallback": (P, "A failure hands the chat to staff; no second-provider failover", "P2", "Add secondary provider", ""),
      "Rate limiting": (P, "Reply limits per conversation, no provider-side limiter", "P2", "", ""),
      "Model discovery": (P, "Curated lists, not live discovery", "P3", "", ""),
      "Google Vertex": (NT, "Gemini API supported; Vertex AI project auth not separately tested", "P2", "Live test", "GCP credentials")}),
    ("RAG and knowledge base", "/knowledge (Knowledge.tsx)", "api/routes/knowledge.py, rag/*, services/web_import.py", "Document, DocumentChunk", "knowledge.manage/approve", V, "test_core, test_core_v2, test_web_import",
     ["PDF, Word, Excel, CSV and text ingestion", "Markdown and website ingestion", "OCR", "Document extraction", "Chunking", "Embedding generation", "Vector search", "Semantic and keyword search", "Hybrid retrieval", "Reranking",
      "Source citations", "Categories", "Document version control", "Approval and publication workflow", "Duplicate detection", "Deletion and reindexing", "Knowledge testing", "Access control", "Retrieval quality"],
     {"OCR": (M, "Scanned documents cannot be read", "P2", "Add OCR step", ""), "Reranking": (M, "No reranker", "P2", "Add reranker", ""),
      "Embedding generation": (P, "Hashing embedder, not a neural model", "P2", "Use real embeddings", "Embedding provider"),
      "Vector search": (P, "Works on hashed vectors", "P2", "", ""),
      "Retrieval quality": (P, "Tested on small corpora; real content not loaded yet", "P1", "Evaluate with hospital content", "Content")}),
    ("WhatsApp Business integration", "/inbox, /whatsapp-templates", "channels/whatsapp.py, api/routes/webhooks.py", "WebhookEvent, WhatsAppTemplate", "settings.manage", B, "test_whatsapp_templates, test_webhook_retry, test_integration_setup; live not verified",
     ["Meta Cloud API integration", "Webhook verification", "Webhook signature validation", "Incoming message handling", "Outgoing message delivery", "Status updates", "Text messages", "Images and documents",
      "Audio and voice notes", "Interactive buttons", "Approved templates", "Media storage", "Retry mechanisms", "Duplicate-message prevention", "24-hour service window", "Consent and opt-out", "Human handover", "Broadcasts", "Appointment reminders"],
     {"Webhook verification": (V, "", "", "", ""), "Webhook signature": (V, "", "", "", ""), "Duplicate-message": (V, "", "", "", ""), "24-hour": (V, "", "", "", ""),
      "Consent and opt-out": (V, "", "", "", ""), "Approved templates": (P, "Local template management verified; approval at Meta unverified", "P1", "Approve in Meta", "Meta"),
      "Interactive buttons": (NT, "Not exercised", "P3", "", ""), "Human handover": (V, "", "", "", ""), "Media storage": (V, "", "", "", ""), "Retry mechanisms": (V, "", "", "", "")}),
    ("Appointment management", "/appointments (Operations.tsx)", "api/routes/operations.py", "Appointment, AppointmentSlot, WaitingEntry", "appointments.view/manage", V, "test_api, test_optical, test_attendance; e2e",
     ["Calendar", "Available slots", "Creation", "Confirmation", "Cancellation", "Rescheduling", "Department schedules", "Specialist schedules", "Waiting lists", "Reminders", "No-show tracking", "History",
      "Standard consultations", "Fast Track/Express consultations", "VIP consultations", "Outreach appointments", "Double-booking prevention", "Patient identity verification", "EHR synchronisation"],
     {"EHR synchronisation": (B, "No EHR connector", "P1", "Build connector", "EHR API specs"), "Outreach appointments": (P, "Outreach events are separate from slots", "P3", "", ""),
      "Specialist schedules": (P, "Specialist is a text field on slots", "P3", "", ""), "Fast Track": (P, "A price category, not a separate schedule", "P3", "", ""),
      "VIP consultations": (P, "Price category and VIP flag for patients", "P3", "", "")}),
    ("EHR and hospital database integration", "none", "services/ehr.py, ai/tools.py", "none", "n/a", MO, "Local and mock_ehr connectors with circuit breaker",
     ["Secure API architecture", "Patient lookup", "Availability lookup", "Registration integration", "Authorised data retrieval", "Authentication", "API permission enforcement", "Data validation", "Audit logging",
      "Synchronisation", "Connection failure handling", "Retry mechanisms", "Protection of sensitive information", "No unrestricted queries by the AI"],
     {"Secure API architecture": (V, "Named operations only", "", "", ""), "API permission enforcement": (V, "", "", "", ""), "Data validation": (V, "", "", "", ""), "Audit logging": (V, "", "", "", ""),
      "Connection failure": (V, "", "", "", ""), "Retry mechanisms": (V, "", "", "", ""), "Protection of sensitive": (V, "", "", "", ""), "No unrestricted queries": (V, "", "", "", "")}),
    ("Patient and contact management", "/contacts (Inbox.tsx)", "api/routes/patients.py", "Contact, ContactPoint", "contacts.view/manage", V, "test_contact_import, test_patients_tasks; e2e contacts",
     ["Creation", "Patient profiles", "Identification", "Contact details", "Communication history", "Preferences", "Language preferences", "Consent management", "Duplicate detection", "Merging", "Search and filters", "Follow-up history", "Authorised editing", "Privacy and deletion procedures"],
     {"Privacy and deletion": (P, "Retention policies exist; legal review pending", "P1", "Data-protection review", "Hospital approval")}),
    ("Hospital services and pricing", "/services (Operations.tsx)", "api/routes/operations.py, services/hospital_facts.py", "HospitalService, ServicePrice", "services.manage, pricing.approve", V, "test_price_list, test_hospital_facts",
     ["Departments", "Services catalogue", "Consultation categories", "Approved prices", "Service descriptions", "Insurance information", "Opening hours", "Specialist availability", "Preparation instructions", "Price updates", "Approval workflows", "Accurate retrieval by AI"],
     {"Insurance information": (P, "Only example text exists", "P2", "Replace with real text", "Hospital content"), "Specialist availability": (P, "Specialist is a text label on slots", "P3", "", ""),
      "Preparation instructions": (P, "Draft written; clinician approval pending", "P0", "Clinician approval", "Clinician"), "Service descriptions": (P, "Names only; descriptions come from documents", "P3", "", "")}),
    ("AI voice contact centre", "/calls (Extras.tsx)", "channels/voice.py (mock STT/TTS)", "CallRecord", "calls.view", MO, "No Asterisk/Issabel/SIP code",
     ["Issabel/Asterisk architecture", "SIP connectivity", "Incoming calls", "Outgoing calls", "Queues", "Routing", "Transfer", "IVR", "Missed-call tracking", "Call history", "Speech-to-text", "Text-to-speech",
      "AI voice conversations", "Human transfer", "Recording and consent", "Transcription", "Summarisation", "Analytics", "After-hours handling"],
     {"Call history": (MO, "Records exist but are simulated", "P1", "", "PBX"), "Issabel/Asterisk": (M, "No integration code", "P1", "Build ARI/AGI bridge", "PBX access"),
      "SIP": (M, "", "P1", "", "PBX access"), "IVR": (M, "", "P1", "", "PBX access")}),
    ("Human agent workspace", "/inbox, /tasks", "api/routes/conversations.py, tasks.py", "FollowUpTask, ConversationSummary", "conversations.reply", V, "test_workspace, test_summaries, test_patients_tasks; e2e workspace",
     ["Availability", "Assigned conversations", "Takeover", "AI suggested responses", "Summaries", "Internal notes", "Patient panel", "Saved replies", "Notifications", "Workload monitoring", "Follow-up tasks", "Transfers", "Supervisor assistance", "Productivity reporting"],
     {"Supervisor assistance": (P, "Supervisors can take over; no live coaching", "P3", "", "")}),
    ("Intelligent routing and escalation", "/inbox, /sla", "services/routing.py, sla.py", "Escalation, SLAPolicy", "sla.manage", V, "test_routing, test_quality_sla",
     ["Department routing", "Skill routing", "Language routing", "Availability", "Priority routing", "Workload assignment", "Urgent escalation", "Complaint escalation", "Supervisor escalation", "SLA escalation", "After-hours routing", "Unanswered alerts", "Configurable policies"],
     {"Skill routing": (P, "Department and language only", "P3", "", "")}),
    ("Complaints, tickets and feedback", "/tickets, /feedback", "api/routes/operations.py", "Ticket, SurveyResponse, FeedbackRequest", "tickets.manage", V, "test_api, test_surveys, test_engagement",
     ["Creation", "References", "Categories", "Assignment", "Priority", "Deadlines", "SLA tracking", "Escalation", "Attachments", "Internal comments", "Status history", "Resolution", "Patient notifications", "Surveys", "Analytics", "Reopening"],
     {"Attachments": (NT, "Not separately tested", "P3", "", ""), "Patient notifications": (P, "Simulated sending only", "P2", "", "Live sending")}),
    ("Communication automation", "/automation, /workflows", "services/automation.py, workflows.py, updates.py", "AutomationRun, WorkflowDefinition", "automation.manage", V, "test_workflows, test_updates, test_outbound, test_stabilisation",
     ["Workflow creation", "Triggers", "Conditions", "Scheduled actions", "Execution", "Delays", "Multi-step", "Templates", "Appointment reminders", "Follow-ups", "Complaint notifications", "Approval", "Retry", "History", "Error handling", "Consent enforcement", "External automation integrations", "Scheduled timing in production"],
     {"External automation": (M, "No n8n or outbound webhook connector", "P3", "", ""), "Scheduled timing in production": (NT, "Not observed over time on Render", "P2", "Pilot", "")}),
    ("Website chat and patient portal", "/webchat", "api/routes/public.py", "Conversation (webchat)", "public", P, "test_security_matrix only (widget routes); browser sweep of /webchat",
     ["Embeddable chatbot", "Mobile responsiveness", "English and French", "AI responses", "Human transfer", "Integration configuration", "Conversation continuity", "Portal authentication", "Appointment verification", "Privacy notices", "Consent", "Session security", "Abuse protection"],
     {"Portal authentication": (M, "No authenticated patient portal", "P2", "Build portal", ""), "Embeddable chatbot": (NT, "No dedicated functional test located; only the access matrix and the page sweep touch it", "P2", "Add widget end-to-end test", ""), "Mobile": (NT, "No dedicated functional test located; only the access matrix and the page sweep touch it", "P2", "Add widget end-to-end test", ""), "English and French": (NT, "No dedicated functional test located; only the access matrix and the page sweep touch it", "P2", "Add widget end-to-end test", ""),
      "AI responses": (NT, "No dedicated functional test located; only the access matrix and the page sweep touch it", "P2", "Add widget end-to-end test", ""), "Human transfer": (NT, "No dedicated functional test located; only the access matrix and the page sweep touch it", "P2", "Add widget end-to-end test", ""), "Session security": (NT, "No dedicated functional test located; only the access matrix and the page sweep touch it", "P2", "Add widget end-to-end test", ""), "Abuse protection": (NT, "No dedicated functional test located; only the access matrix and the page sweep touch it", "P2", "Add widget end-to-end test", ""), "Integration configuration": (NT, "No dedicated functional test located; only the access matrix and the page sweep touch it", "P2", "Add widget end-to-end test", "")}),
    ("Reporting and BI", "/reports, /bi", "api/routes/analytics.py, extras.py", "none", "reports.view", V, "test_api (reports), test_bi_audit",
     ["Executive reports", "Operational reports", "Department reports", "Agent performance", "Conversation analytics", "Channel performance", "Satisfaction", "Complaints analysis", "AI quality", "Appointments analysis", "SLA reports", "Outreach reports",
      "Campaign reports", "Financial reports", "Technical reliability reports", "Filtering", "Drill-down", "PDF, Excel and CSV exports", "Scheduled reports", "BI Assistant accuracy", "Every KPI recomputed independently"],
     {"Scheduled reports": (P, "Morning briefing only", "P2", "", ""), "Financial reports": (P, "Estimated costs only", "P2", "", ""),
      "Every KPI recomputed": (P, "Dashboard totals recounted with plain SQL and match; other reports not yet recounted", "P2", "Extend the recount to other reports", ""), "Technical reliability": (P, "Health page only", "P3", "", ""), "AI quality": (P, "Feedback buttons and QA scores", "P3", "", "")}),
    ("FinOps and AI cost management", "/costs", "api/routes/costs.py", "CostEntry, AIUsageRecord", "costs.view", P, "test_costs_usage",
     ["Token consumption", "Input and output tokens", "Embedding costs", "Provider usage", "WhatsApp messaging costs", "Voice processing costs", "Storage and hosting costs", "Configurable unit prices", "Cost per conversation", "Provider comparison", "Budget thresholds", "Budget alerts", "Forecasting", "USD and FCFA", "Cost simulation", "Estimated versus actual"],
     {"Token consumption": (V, "", "", "", ""), "Input and output": (V, "", "", "", ""), "Configurable unit": (V, "", "", "", ""), "Budget": (V, "", "", "", ""), "Cost simulation": (V, "", "", "", ""), "USD and FCFA": (V, "", "", "", ""),
      "Voice processing": (MO, "No real voice usage", "P3", "", ""), "Estimated versus actual": (P, "No invoice import", "P2", "", "Billing data"), "Embedding costs": (P, "Hash embedder has no cost", "P3", "", "")}),
    ("User management and access control", "/users", "api/routes/auth_users.py, deps.py", "User, Role, AuthSession", "users.manage", V, "test_security_matrix, test_sessions, test_security, test_admin_authority",
     ["Create and modify", "Activate and deactivate", "Password management", "Multifactor authentication", "RBAC", "Granular permissions", "Department restrictions", "Session management", "Lockout", "Authentication security", "Activity history", "Custom roles", "API-level enforcement", "Per-role tests"],
     {"Department restrictions": (P, "Patient scope exists; department-level data limits partial", "P2", "", "")}),
    ("Cybersecurity, privacy and auditing", "/audit", "core/*, middleware", "AuditLog, LoginAttempt", "audit.view", P, "test_security, test_security_remediation, test_static_safety; docs/DEPENDENCY_AUDIT.md",
     ["Authentication bypass", "Broken access control", "Insecure direct object references", "SQL injection", "XSS", "CSRF", "Rate limiting", "Secret management", "Encryption", "API security", "File upload security", "Webhook security",
      "Dependency vulnerabilities", "Sensitive information exposure", "Audit trail integrity", "Retention", "Deletion", "Consent", "Backup security", "Prompt injection", "Data leakage through AI", "Unauthorised AI tool execution"],
     {"Broken access control": (V, "", "", "", ""), "SQL injection": (V, "", "", "", ""), "Webhook security": (V, "", "", "", ""), "File upload": (V, "", "", "", ""), "Prompt injection": (V, "", "", "", ""),
      "Unauthorised AI tool": (V, "", "", "", ""), "Dependency": (P, "Audit document, no continuous scan", "P2", "Add CI scan", ""), "Rate limiting": (P, "Login and some routes", "P2", "", ""),
      "Encryption": (P, "Backups and secrets encrypted; database encryption is the host's", "P2", "", ""), "XSS": (V, "", "", "", ""), "CSRF": (V, "", "", "", ""), "Secret management": (V, "", "", "", ""),
      "Audit trail integrity": (P, "No tamper-proofing beyond permissions", "P2", "", ""), "Retention": (P, "Policies exist; legal review pending", "P1", "", "Hospital approval"),
      "Deletion": (P, "Legal review pending", "P1", "", "Hospital approval"), "Data leakage": (P, "Names masked before model calls; external model use needs hospital authorisation", "P1", "", "Authorisation"),
      "Backup security": (P, "", "P2", "", ""), "Consent": (V, "", "", "", "")}),
    ("AI healthcare safety and governance", "/governance", "ai/guardrails.py, orchestrator.py", "AIFeedback, Escalation", "ai.govern", P, "test_core (safety), test_governance, test_ai_control",
     ["Patient safety guardrails", "Clinical limitations", "Hallucination prevention", "Approved knowledge retrieval", "Uncertainty handling", "Clinical escalation", "Urgent symptom recognition", "Multilingual safety", "Privacy", "Medical questions",
      "Human review", "Response evaluation", "Incident reporting", "Prompt injection resistance", "Multi-intent messages (symptoms + location + prices)", "Clinician approval of wording"],
     {"Approved knowledge": (V, "", "", "", ""), "Urgent symptom": (V, "", "", "", ""), "Prompt injection": (V, "", "", "", ""), "Clinical limitations": (V, "", "", "", ""), "Human review": (V, "", "", "", ""),
      "Multi-intent": (P, "Rule-based handling tested; real-model behaviour not evaluated", "P0", "Evaluate on the live model", "Groq key"), "Clinician approval": (B, "Pending", "P0", "Clinician sign-off", "Clinician"),
      "Response evaluation": (P, "Feedback buttons; no scored benchmark on the live model", "P1", "", "")}),
    ("System monitoring and health", "/health", "api/routes/admin.py, services/diagnostics.py", "AppSetting (heartbeat)", "settings.manage", P, "test_api, test_integration_setup (health)",
     ["Application health", "Database availability", "AI provider availability", "Channel health", "Worker health", "Scheduled job monitoring", "Error logs", "Latency", "Resource consumption", "Failure alerts", "Webhook monitoring", "Queue monitoring", "Operational dashboards"],
     {"Application health": (V, "", "", "", ""), "Database": (V, "", "", "", ""), "Worker health": (V, "", "", "", ""), "Scheduled job": (V, "", "", "", ""), "Resource consumption": (M, "No CPU or memory metrics", "P3", "", ""),
      "Failure alerts": (P, "In-app only; no external alerting", "P2", "", ""), "Latency": (P, "AI latency only", "P3", "", ""), "Queue monitoring": (P, "Bulk send counts only", "P3", "", "")}),
    ("Backup and disaster recovery", "/backups", "services/automation.py", "BackupRecord", "settings.manage", P, "test_api, test_core_v2, test_stabilisation (backup create and verify)",
     ["Database backups", "File backups", "Configuration backups", "Scheduling", "Encryption", "Retention", "Restore functionality", "Disaster recovery procedures", "Recovery documentation", "Restoration test in isolation"],
     {"Database backups": (V, "", "", "", ""), "Scheduling": (V, "", "", "", ""), "Encryption": (V, "", "", "", ""), "Retention": (V, "", "", "", ""), "File backups": (P, "Database only", "P2", "", ""),
      "Configuration backups": (P, "Settings live inside the database", "P3", "", ""), "Restore functionality": (P, "Restore into an isolated scratch database exists and is tested; restoring over the live database is deliberately not offered", "P2", "Document the manual recovery steps", ""), "Restoration test": (V, "", "", "", ""),
      "Disaster recovery procedures": (P, "Deployment documents only", "P2", "", ""), "Recovery documentation": (P, "", "P2", "", "")}),
    ("System settings", "/settings", "api/routes/admin.py", "AppSetting", "settings.manage", V, "test_api, test_admin_authority, test_stabilisation",
     ["Hospital profile", "Branding", "Departments", "Business hours", "Holidays", "Language settings", "Notification preferences", "Channel settings", "AI configuration", "Security settings", "General configuration", "Themes", "Persistence", "Validation"], {}),
    ("Email management", "/email", "api/routes/email.py, services/mail.py", "EmailMessage, EmailThread, Mailbox", "email.manage", P, "test_email, test_mailboxes",
     ["Sending", "Receiving", "Threading", "Attachments", "Templates", "Mailbox synchronisation", "Delivery errors", "Live mailbox verified"],
     {"Live mailbox": (B, "Not exercised by this audit", "P2", "Live test", "SMTP/IMAP"), "Sending": (V, "", "", "", ""), "Receiving": (V, "", "", "", "")}),
    ("Newsletter studio", "/newsletters", "api/routes/newsletter_studio.py", "Newsletter, NewsletterTemplate", "campaigns.manage", V, "test_newsletter_studio; e2e studio",
     ["Editor", "Previews", "Audiences", "Scheduling", "Approvals", "Unsubscribe", "Reporting", "Images"], {}),
    ("Campaigns and WhatsApp broadcasts", "/campaigns, /whatsapp-broadcasts", "api/routes/campaigns.py, services/outbound.py", "Campaign, WhatsAppBroadcast", "campaigns.manage", V, "test_campaign_approval, test_outbound, test_engagement",
     ["Creation", "Audience selection", "Calendar", "Approval", "Scheduling", "Execution", "Analytics", "Approved templates", "Consent", "Delivery tracking", "Failed-message handling", "Live sending verified"],
     {"Live sending verified": (B, "Simulated only", "P1", "Live test", "Meta/SMTP")}),
    ("Sentiment analysis", "/sentiment", "services/sentiment.py", "SentimentResult", "analytics.view", P, "test_sentiment",
     ["Classification", "Multilingual processing", "Trends", "Alerts"],
     {"Classification": (P, "Heuristic word lists, not a trained model", "P3", "Train or adopt a model", ""), "Alerts": (NT, "", "P3", "", "")}),
    ("Quality assurance", "/qa", "api/routes/quality.py", "QAScorecard", "qa.manage", V, "test_quality_sla", ["Criteria", "Score calculation", "Authorised reviewers", "Feedback", "Reporting"], {}),
    ("SLA management", "/sla", "services/sla.py", "SLAPolicy", "sla.manage", V, "test_quality_sla", ["Deadlines", "Business hours", "Escalation", "Breach alerts"], {}),
    ("Patient referrals and outreach", "/referrals, /outreach", "api/routes/engagement.py", "Referral, OutreachEvent", "referrals.manage", V, "test_api (referrals, outreach), test_quality_sla",
     ["Referral creation", "Department assignment", "Status tracking", "Completion", "Events", "Participants", "Screening campaigns", "Follow-ups"], {}),
    ("Workforce management", "/workforce", "services/workforce.py", "Shift, Leave, Holiday", "workforce.manage", V, "test_workforce, test_attendance", ["Shifts", "Availability", "Workload", "Supervisor management"], {}),
    ("Notification centre", "/notifications", "api/routes/extras.py", "Notification", "any", V, "test_api, test_workspace, test_quality_sla (notifications)", ["Delivery", "Read status", "Actionable links", "Role-based access"], {}),
    ("Visual workflow builder", "/workflows", "services/workflows.py", "WorkflowDefinition, WorkflowRun", "automation.manage", V, "test_workflows",
     ["Editing", "Trigger execution", "Validation", "Branching", "Execution history"], {"Branching": (P, "Linear steps with conditions", "P3", "", "")}),
    ("After-hours management", "/settings", "services/routing.py", "Holiday, AppSetting", "settings.manage", V, "test_routing (after hours), test_workforce (holidays)", ["Schedules", "Holidays", "Automatic responses", "Next-day follow-ups"], {}),
    ("Surgery status tracker", "/surgery", "api/routes/surgery.py, services/surgery.py", "SurgeryCase, StatusLookup, UpdateNotice", "appointments.view/manage", V, "test_surgery, test_updates",
     ["EHR number and date of birth check", "Lockout after three failures", "No staff notes or costs shown", "Excel import", "Updates to send", "Automatic sending", "Live EHR source"],
     {"Live EHR source": (B, "Excel is the source", "P2", "", "EHR API specs"), "Automatic sending": (P, "Off by default; live templates unapproved", "P1", "", "Meta")}),
    ("Optical shop, calendar, VIP and memory", "/optical, /calendar", "api/routes/optical.py, engagement.py", "OpticalOrder, MessageOccasion, VipProfile, PatientMemory", "various", V, "test_optical, test_engagement",
     ["Optical orders and status", "Glasses-ready update", "Message calendar", "Feedback requests", "VIP priority", "Patient memory"], {}),
]

ROWS = []
for mod, fe, be, model, perm, base, evid, reqs, over in MODS:
    for req in reqs:
        status, problem, sev, action, dep = base, "", "", "", ""
        for key, val in over.items():
            if key.lower() in req.lower():
                status, problem, sev, action, dep = val
                break
        func = "PASS (automated)" if status == V else "Not applicable" if status in (M, MO, B) else "Partial / not run"
        integ = "Simulated only" if status == MO else "Blocked (credentials)" if status == B else "Local only"
        sec = "Covered by access matrix test" if perm not in ("public", "n/a", "any") and status == V else "Not separately tested"
        ROWS.append([f"R-{len(ROWS) + 1:03d}", mod, req, "As described in the audit brief", fe, be, model, perm, status, func, integ, sec, evid, problem, sev, action, dep])
head = ["Requirement ID", "Module", "Feature", "Expected behavior", "Frontend route/component", "Backend endpoint/service", "Database model", "Permission requirements", "Implementation status",
        "Functional test result", "Integration test result", "Security test result", "Evidence", "Identified problem", "Severity", "Recommended corrective action", "Dependencies"]
out = pathlib.Path(__file__).parent
with open(out / "02_REQUIREMENTS_TRACEABILITY_MATRIX.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(head)
    w.writerows(ROWS)

by = collections.defaultdict(collections.Counter)
for r in ROWS:
    by[r[1]][r[8]] += 1
tot = collections.Counter()
lines = ["# Module completion summary", "", "Verified completion = VERIFIED / all rows (no row is marked not applicable). Untested, simulated, partial and blocked rows earn no credit.",
         "Implementation coverage = rows that are not MISSING and not MOCK ONLY.", "",
         "| Module | Reqs | Verified | Partial | Missing | Non-functional | Blocked | Mock only | Not tested | Verified % | Implemented % | P0 issues |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for mod, *_ in MODS:
    c = by[mod]
    n = sum(c.values())
    tot.update(c)
    crit = sum(1 for r in ROWS if r[1] == mod and r[14] == "P0")
    lines.append(f"| {mod} | {n} | {c[V]} | {c[P]} | {c[M]} | {c[N]} | {c[B]} | {c[MO]} | {c[NT]} | {round(100 * c[V] / n)}% | {round(100 * (n - c[M] - c[MO]) / n)}% | {crit} |")
n = sum(tot.values())
lines += ["", f"**Total:** {n} requirements. Verified {tot[V]} ({round(100 * tot[V] / n)}%). Partial {tot[P]}. Missing {tot[M]}. Non-functional {tot[N]}. Blocked {tot[B]}. Mock only {tot[MO]}. Not tested {tot[NT]}.",
          f"Implementation coverage (not missing, not mock): {round(100 * (n - tot[M] - tot[MO]) / n)}%. Verified functional coverage: {round(100 * tot[V] / n)}%.", "",
          "Status is the auditor's judgement from tests and code inspection. The audit is not independent and used synthetic data only; see 00_EXECUTIVE_AUDIT_SUMMARY.md."]
(out / "15_MODULE_COMPLETION_SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")
gap = ["# Gap analysis (generated from the matrix)", ""]
for sev in ("P0", "P1", "P2", "P3"):
    gap.append(f"## {sev}")
    for r in ROWS:
        if r[13] and r[14] == sev:
            gap.append(f"- {r[0]} {r[1]}: {r[2]} [{r[8]}]. {r[13]}. Fix: {r[15] or 'to be defined'}. Depends on: {r[16] or 'nothing external'}")
    gap.append("")
(out / "11_GAP_ANALYSIS.md").write_text("\n".join(gap), encoding="utf-8")
print(n, dict(tot))
