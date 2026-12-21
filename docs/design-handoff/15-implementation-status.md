# 15 — Implementation Status Matrix

Classification of every feature by implementation status. The redesigned frontend must preserve all "Live" and "Functional (Demo)" features identically.

---

## Status Legend

| Status | Meaning |
|--------|---------|
| **Live** | Fully functional with real data flow, backend API complete |
| **Functional (Demo)** | Works end-to-end but uses synthetic/mock data |
| **Stub (Frontend)** | UI exists but no backend wiring or mock data only |
| **Stub (Backend)** | API endpoint exists but returns placeholder data |
| **Planned** | Mentioned in code/docs but not implemented |
| **Blocked** | Implementation started but blocked on external dependency |

---

## Feature Matrix

### Core Platform
| Feature | Frontend | Backend | Status | Notes |
|---------|----------|---------|--------|-------|
| Login / JWT auth | Complete | Complete | **Live** | scrypt hashing, rate limiting, lockout |
| MFA (TOTP) | Complete | Complete | **Live** | QR setup, enable/disable |
| Role-based permissions | Complete | Complete | **Live** | 32 permissions, 14 roles |
| Dark mode | Complete | N/A | **Live** | CSS token system, localStorage persist |
| EN/FR language toggle | Partial | N/A | **Functional** | ~40 strings translated, most labels EN-only |
| WebSocket real-time | Complete | Complete | **Live** | conversation.updated, governance, settings |
| Search dialog (Cmd+K) | Complete | N/A | **Live** | Searches nav items only |

### Conversations & Inbox
| Feature | Frontend | Backend | Status | Notes |
|---------|----------|---------|--------|-------|
| Conversation list | Complete | Complete | **Live** | Filters, search, pagination |
| Thread view (messages) | Complete | Complete | **Live** | Bubbles, escalation banners |
| Agent takeover/release | Complete | Complete | **Live** | Locking, ownership enforcement |
| Resolve conversation | Complete | Complete | **Live** | |
| Send reply | Complete | Complete | **Live** | Outbound delivery depends on channel adapter |
| Internal notes | Complete | Complete | **Live** | |
| Conversation tags | Complete | Complete | **Live** | Normalized table + JSON sync |
| Saved replies picker | Complete | Complete | **Live** | Scope filtering, usage tracking |
| Mark as read | Complete | Complete | **Live** | |
| Contact directory | Complete | Complete | **Live** | Search by name/phone |
| Contact detail + timeline | Complete | Complete | **Live** | Unified timeline |
| WhatsApp simulator | Complete | Complete | **Functional (Demo)** | Demo/sandbox only |

### AI Pipeline
| Feature | Frontend | Backend | Status | Notes |
|---------|----------|---------|--------|-------|
| Inbound message pipeline | N/A | Complete | **Functional (Demo)** | Uses mock AI adapter |
| AI agent configuration | Complete | Complete | **Live** | Tools, model, instructions |
| Prompt versioning | Complete | Complete | **Live** | Auto-increment on instruction change |
| AI provider management | Complete | Complete | **Live** | CRUD, health check, default |
| AI governance / kill switch | Complete | Complete | **Live** | Audited, reason required |
| AI playground | Complete | Complete | **Functional (Demo)** | Test traffic, excluded from KPIs |
| AI usage statistics | Complete | Complete | **Live** | Per-provider/model aggregation |
| RAG knowledge retrieval | N/A | Complete | **Functional (Demo)** | TF-IDF local embedder |
| Retrieval testing UI | Complete | Complete | **Live** | Scored results with confidence |
| Intent classification | N/A | Complete | **Functional (Demo)** | Regex/keyword-based, mock LLM |
| Tool execution | N/A | Complete | **Functional (Demo)** | Appointment booking, pricing, etc. |

### Knowledge Base
| Feature | Frontend | Backend | Status | Notes |
|---------|----------|---------|--------|-------|
| Document CRUD | Complete | Complete | **Live** | |
| File upload (PDF/DOCX/TXT) | Complete | Complete | **Live** | Text extraction |
| Status workflow | Complete | Complete | **Live** | draft→review→approved→published |
| Four-eyes approval | Complete | Complete | **Live** | Author cannot approve own doc |
| Document chunking + indexing | N/A | Complete | **Live** | Auto on create/edit |
| Category taxonomy | Complete | Complete | **Live** | 21 ophthalmology categories |

### Operations
| Feature | Frontend | Backend | Status | Notes |
|---------|----------|---------|--------|-------|
| Appointment slots | Complete | Complete | **Live** | |
| Appointment booking | Complete | Complete | **Live** | Capacity check, idempotency |
| Appointment reschedule | Complete | Complete | **Live** | |
| Appointment cancel | Complete | Complete | **Live** | |
| Services & pricing | Complete | Complete | **Live** | Draft→approved→retired |
| Ticket CRUD | Complete | Complete | **Live** | SLA timer, resolution required |
| Ticket history timeline | Complete | Complete | **Live** | |
| Patient feedback | Complete | Complete | **Live** | Survey responses, ratings |
| Outreach events | Complete | Complete | **Live** | CRUD + participants |

### Marketing & Communications
| Feature | Frontend | Backend | Status | Notes |
|---------|----------|---------|--------|-------|
| Campaigns CRUD | Complete | Complete | **Live** | Approval workflow |
| Campaign delivery | Frontend only | Stub | **Stub** | No actual send mechanism |
| Email newsletters | Complete | Complete | **Live** | CRUD, HTML editor |
| Newsletter delivery | Frontend only | Stub | **Blocked** | Needs SMTP config |
| WhatsApp templates | Complete | Complete | **Live** | Read-only sync view |
| WhatsApp broadcasts | Complete | Complete | **Live** | CRUD |
| Broadcast delivery | Frontend only | Stub | **Blocked** | Needs WhatsApp API |

### Analytics & Reporting
| Feature | Frontend | Backend | Status | Notes |
|---------|----------|---------|--------|-------|
| Dashboard KPIs | Complete | Complete | **Live** | Real-time from DB |
| Trend comparison (Delta) | Complete | Complete | **Live** | Period-over-period |
| Daily volume chart | Complete | Complete | **Live** | |
| Channel/status/intent charts | Complete | Complete | **Live** | |
| Language mix chart | Complete | Complete | **Live** | |
| Cost management | Complete | Complete | **Live** | Estimates from usage records |
| Sentiment dashboard | Complete | Complete | **Functional (Demo)** | Heuristic analyzer |
| BI Assistant | Stub | Stub | **Stub** | Chat UI exists, backend not wired |
| Operational reports | Complete | Complete | **Live** | JSON/CSV/XLSX/PDF export |

### Administration
| Feature | Frontend | Backend | Status | Notes |
|---------|----------|---------|--------|-------|
| User management | Complete | Complete | **Live** | CRUD, role assignment |
| Audit log | Complete | Complete | **Live** | All significant actions logged |
| System health checks | Complete | Complete | **Live** | 13 component checks |
| Settings management | Complete | Complete | **Live** | |
| Backup create/verify | Complete | Complete | **Live** | Encrypted, SHA256 verified |
| Automation settings | Complete | Complete | **Live** | Reminder/survey/ticket toggles |
| Automation execution | Complete | Complete | **Functional (Demo)** | Scheduler runs in-process |
| SLA policies | Complete | Complete | **Live** | CRUD, status checking |
| QA scorecards | Complete | Complete | **Live** | 9-dimension evaluation |
| QA summary | Complete | Complete | **Live** | Aggregation by dimension/agent |
| Workflow builder | Complete | Complete | **Functional (Demo)** | CRUD + simulated execution |
| Referral management | Complete | Complete | **Live** | Status transitions, stats |
| Integrations view | Complete | Partial | **Functional** | Health check only, no deep config |
| Notifications center | Complete | Complete | **Live** | CRUD, unread badge |

### Channel Adapters
| Channel | Adapter | Status | Notes |
|---------|---------|--------|-------|
| WhatsApp | Complete | **Blocked** | Needs WHATSAPP_* env vars + public HTTPS |
| WebChat (public) | Complete | **Live** | JWT session, rate limited |
| SMS | Written | **Blocked** | Needs SMS_API_URL + token |
| Email (SMTP) | Written | **Blocked** | Needs SMTP_* env vars |
| Voice (Asterisk) | Simulated | **Planned** | Text-based simulation only |

---

## Counts Summary

| Status | Count |
|--------|-------|
| Live | 52 |
| Functional (Demo) | 10 |
| Stub | 3 |
| Blocked | 4 |
| Planned | 1 |
| **Total features** | **70** |
