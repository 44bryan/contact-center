# Technical architecture (v0.2.0)

Modular monolith: one FastAPI application with clear internal module boundaries, one PostgreSQL
database, one React single-page app. Diagrams are Mermaid (rendered by GitHub and the VS Code
"Markdown Preview Mermaid Support" extension). Dashed boxes are **planned**, not built.

## High-level architecture

```mermaid
flowchart LR
  subgraph Channels
    WA[WhatsApp Cloud API]
    SIM[Simulator / Playground]
    WEB[Website chat widget]
    VSIM[Call simulator]
    VOICE[Issabel / Asterisk]:::planned
  end
  subgraph Platform["MICEI platform (hospital-owned)"]
    GW[Webhook + REST API<br/>signature check, auth, RBAC]
    CONV[Conversation engine<br/>dedupe, AI/human lock, kill switch]
    ORCH[AI orchestrator<br/>safety → intent → agent → flow]
    GR[Guardrails]
    RAG[RAG retriever<br/>published documents only]
    TOOLS[Typed tool registry<br/>per-agent allow-list]
    DB[(PostgreSQL)]
    UI[React dashboard]
  end
  subgraph Providers["Model providers (configurable)"]
    MOCK[Mock]
    LLM[Bedrock / Anthropic / OpenAI / Azure / Google / local]
  end
  subgraph Hospital["Hospital on-premises"]
    EHR[EHR + appointment system]:::planned
  end
  WA --> GW
  SIM --> GW
  WEB --> GW
  VSIM --> GW
  VOICE -.-> GW
  GW --> CONV --> ORCH
  ORCH --> GR
  ORCH --> RAG --> DB
  ORCH --> TOOLS --> DB
  TOOLS -.->|EHR adapter| EHR
  ORCH -->|sources + question only| LLM
  ORCH --> MOCK
  CONV --> DB
  UI <-->|REST + WebSocket| GW
  classDef planned stroke-dasharray: 5 5,fill:#f8fafc,color:#64748b
```

The model never receives database access, credentials or tool handles. It receives the redacted
question plus approved source text, and returns text that is validated before delivery.

## AI decision flow (one inbound message)

```mermaid
flowchart TD
  A[Inbound message] --> B{Duplicate id?}
  B -- yes --> Z[Ignore]
  B -- no --> C[Store message, find contact + conversation]
  C --> D{Human in control?}
  D -- yes --> H[Queue for agent — AI silent]
  D -- no --> E{Kill switch on?}
  E -- yes --> H
  E -- no --> F[Detect language]
  F --> G{Emergency wording?}
  G -- yes --> ESC[Approved emergency message<br/>+ urgent escalation]
  G -- no --> I{Injection attempt?}
  I -- yes --> REF[Neutral refusal, no model call]
  I -- no --> J[Classify intent]
  J --> K{Active flow?}
  K -- yes --> FL[Continue booking / cancel /<br/>verification / complaint flow]
  K -- no --> L{Intent}
  L -- human --> ESC2[Hand over]
  L -- clinical --> ESC3[Decline + escalate]
  L -- price / services --> T[Catalogue tool]
  L -- appointment --> FL
  L -- other --> R[Retrieve published knowledge]
  R --> M{Confidence ≥ threshold?}
  M -- no --> CL[Clarify once, then hand over]
  M -- yes --> N[Model composes from sources]
  N --> V{Output valid?}
  V -- no --> X[Send approved source text instead]
  V -- yes --> S[Send reply]
  FL --> S
  T --> S
  S --> U[Record usage, tools, audit; update status]
```

## Appointment booking sequence

```mermaid
sequenceDiagram
  participant P as Patient
  participant O as Orchestrator
  participant T as Tool registry
  participant D as Appointment store
  P->>O: "I'd like a retina appointment tomorrow"
  O->>T: get_available_appointments(retina, date)
  T->>D: query free slots
  D-->>O: slots
  O-->>P: numbered list
  P->>O: "1"
  O-->>P: patient's full name?
  P->>O: name
  O-->>P: summary — reply YES to confirm
  P->>O: "YES"
  O->>T: book_appointment(slot, idempotency_key)
  T->>D: atomic UPDATE … WHERE booked < capacity, then INSERT
  D-->>O: ok + reference (or slot_full)
  O->>T: get_appointment(reference)
  Note over O: only a verified "booked" record<br/>produces a confirmation message
  O-->>P: confirmation with reference
```

If any tool call fails the patient is told that **nothing was changed** and the conversation is escalated.

## WhatsApp message sequence

```mermaid
sequenceDiagram
  participant M as Meta Cloud API
  participant W as /webhooks/whatsapp
  participant C as Conversation engine
  participant S as Sender (mock or live)
  M->>W: POST + X-Hub-Signature-256
  W->>W: verify HMAC with app secret
  W-->>M: 200 immediately
  W->>C: background: handle_inbound(message id)
  C->>C: insert id in webhook_events (unique) — duplicates stop here
  C->>C: orchestrate
  C->>S: send_text (live only if WHATSAPP_LIVE_ENABLED and inside 24 h window)
  S-->>C: sent / simulated / failed
  M->>W: status update (delivered, read, failed)
```

## Human takeover

```mermaid
stateDiagram-v2
  [*] --> AI: new conversation
  AI --> Human: agent clicks Take over
  AI --> Human: escalation (emergency, low confidence, request…)
  AI --> Human: kill switch
  Human --> AI: agent clicks Return to AI
  Human --> Resolved: agent resolves
  AI --> AI: complaint / clinical question (staff notified, AI continues)
  Resolved --> AI: patient writes again
```

`conversations.control` is the single lock. The AI re-reads it after the model call and discards
its reply if an agent took over meanwhile; agents cannot send while the AI holds control.

## Data model (main entities)

```mermaid
erDiagram
  ROLE ||--o{ USER : has
  CONTACT ||--o{ CONVERSATION : has
  CONVERSATION ||--o{ MESSAGE : contains
  CONVERSATION ||--o{ ESCALATION : raises
  CONVERSATION ||--o{ AI_USAGE_RECORD : costs
  CONVERSATION ||--o{ AI_TOOL_EXECUTION : logs
  CONTACT ||--o{ APPOINTMENT : books
  APPOINTMENT_SLOT ||--o{ APPOINTMENT : fills
  DEPARTMENT ||--o{ APPOINTMENT_SLOT : offers
  DEPARTMENT ||--o{ HOSPITAL_SERVICE : provides
  HOSPITAL_SERVICE ||--o{ SERVICE_PRICE : priced
  DOCUMENT ||--o{ DOCUMENT_CHUNK : indexed
  AI_AGENT ||--o{ PROMPT_VERSION : versions
  CONTACT ||--o{ IDENTITY_SESSION : verifies
  CONTACT ||--o{ TICKET : files
```

Also: `ai_providers`, `webhook_events`, `audit_logs`, `app_settings`, `demo_outbox`, `call_records`,
`automation_runs`, `survey_responses`, `backup_records`.
Timestamps are naive UTC; appointment slots are stored in hospital local time (Africa/Douala).

## Hybrid deployment target

```mermaid
flowchart LR
  Internet --> NGINX[Nginx + TLS] --> API[API + UI<br/>cloud or on-prem]
  API --> PG[(PostgreSQL)]
  API -->|HTTPS, approved region| MODEL[Model provider]
  API -.->|outbound VPN / integration gateway| GWY[Hospital integration service]:::planned
  GWY -.-> EHR[(EHR, patient records)]:::planned
  GWY -.-> PBX[Issabel PBX]:::planned
  classDef planned stroke-dasharray: 5 5,fill:#f8fafc,color:#64748b
```

The hospital database is never exposed to the internet or to a model; the planned gateway makes
outbound connections only and exposes a narrow, authenticated API.

## Extension points

| To add | Implement | Then |
|---|---|---|
| A model provider | `LLMProvider` in `app/ai/providers/` | register in `REGISTRY` |
| The EHR | `HospitalBackend` protocol (`app/ai/tools.py`) | select it in `conversation.build_orchestrator` |
| Semantic search | `Embedder` in `app/rag/core.py`; pgvector column on `document_chunks` | re-index documents |
| A channel | parser + sender like `app/channels/whatsapp.py` | call `handle_inbound(channel=…)` |
| A tool | method on the backend + schema in `TOOL_SCHEMAS` | allow it per agent in Agent Studio |
