# 07 — Business Workflows

Core business workflows with Mermaid state diagrams.

---

## 1. Inbound Message Pipeline

```mermaid
flowchart TD
    A[Patient sends message] -->|WhatsApp/SMS/WebChat/Voice| B{Channel Adapter}
    B --> C[Get or Create Contact]
    C --> D[Get or Create Conversation]
    D --> E{AI Enabled?}
    E -->|No| F[Queue for Human]
    E -->|Yes| G[AI Pipeline]
    G --> H[Intent Classification]
    H --> I[Knowledge Retrieval RAG]
    I --> J[Tool Execution]
    J --> K{Confidence >= Threshold?}
    K -->|Yes| L[AI Sends Reply]
    K -->|No| M[Escalate to Human]
    L --> N{Needs Escalation?}
    N -->|No| O[Conversation Continues]
    N -->|Yes| M
    M --> P[Create Escalation Record]
    P --> Q[Notify Assigned Agent]
    Q --> R[Agent Takes Over]
    F --> R
```

## 2. Conversation Lifecycle

```mermaid
stateDiagram-v2
    [*] --> open: Patient sends first message
    open --> ai_handling: AI picks up
    ai_handling --> awaiting_human: AI escalates
    ai_handling --> resolved: AI resolves
    open --> awaiting_human: Queued for human
    awaiting_human --> escalated: Supervisor escalates
    awaiting_human --> human_handling: Agent takes over
    escalated --> human_handling: Agent takes over
    human_handling --> ai_handling: Agent releases to AI
    human_handling --> resolved: Agent resolves
    resolved --> closed: Auto-close after period
    closed --> [*]
```

### Control States
| Status | Control | Description |
|--------|---------|-------------|
| open | ai | New conversation, AI responding |
| ai_handling | ai | AI actively managing |
| awaiting_human | -- | AI requested human help |
| escalated | -- | Supervisor-level escalation |
| human_handling | human | Agent has taken over |
| resolved | -- | Issue resolved |
| closed | -- | Archived |

## 3. Agent Takeover / Release Flow

```mermaid
sequenceDiagram
    participant P as Patient
    participant AI as AI Agent
    participant A as Human Agent
    participant S as System

    P->>AI: Message
    AI->>P: AI Reply
    AI->>S: Confidence too low
    S->>A: Notification: escalation
    A->>S: POST /takeover
    S->>S: Set control=human
    A->>P: Human reply
    P->>A: Patient reply
    A->>S: POST /resolve or /release
    alt Release to AI
        S->>AI: Resume AI handling
    else Resolve
        S->>S: Set status=resolved
    end
```

## 4. Knowledge Document Lifecycle

```mermaid
stateDiagram-v2
    [*] --> draft: Create / Upload
    draft --> under_review: Submit for review
    under_review --> approved: Approve (four-eyes rule)
    under_review --> draft: Return to draft
    approved --> published: Publish
    approved --> draft: Return to draft
    published --> archived: Archive
    published --> draft: Edit (new version)
    archived --> draft: Restore
```

**Four-eyes rule:** Author cannot approve their own document.

## 5. Service Pricing Workflow

```mermaid
stateDiagram-v2
    [*] --> draft: Propose price
    draft --> approved: Approve (pricing.approve)
    approved --> retired: Retire
    draft --> retired: Retire
```

AI only quotes approved prices past their effective_from date.

## 6. Appointment Booking Flow

```mermaid
flowchart TD
    A[Admin creates time slots] --> B[Slots available]
    B --> C{Booking source?}
    C -->|AI via conversation| D[AI calls book_appointment tool]
    C -->|Agent via UI| E[Agent selects slot + enters patient]
    D --> F{Slot has capacity?}
    E --> F
    F -->|Yes| G[Appointment created + confirmation]
    F -->|No| H[Slot full error]
    G --> I{Reschedule?}
    I -->|Yes| J[Select new slot, old freed]
    G --> K{Cancel?}
    K -->|Yes| L[Slot freed, status=cancelled]
```

## 7. Ticket / Complaint Workflow

```mermaid
stateDiagram-v2
    [*] --> open: Create ticket
    open --> in_progress: Assign / Start work
    in_progress --> resolved: Resolve (resolution required)
    resolved --> closed: Close
    open --> closed: Close (resolution required)
    in_progress --> open: Reopen
```

SLA timer starts at creation. Resolution text mandatory. Patient notification on status change.

## 8. Referral Pipeline

```mermaid
stateDiagram-v2
    [*] --> received: Create referral
    received --> contacted: Contact patient
    received --> lost: Patient unreachable
    contacted --> booked: Book appointment
    contacted --> lost: Patient declines
    booked --> completed: Patient attended
    booked --> lost: Patient no-show
```

Conversion rate = completed / (completed + lost).

## 9. Campaign Lifecycle

```mermaid
stateDiagram-v2
    [*] --> draft: Create campaign
    draft --> pending_approval: Submit
    pending_approval --> approved: Approve
    pending_approval --> draft: Reject
    approved --> scheduled: Schedule
    scheduled --> sending: Trigger
    sending --> completed: All sent
    scheduled --> cancelled: Cancel
    draft --> cancelled: Cancel
```

## 10. Automation Scheduler

```mermaid
flowchart TD
    A[Scheduler tick] --> B{Reminders enabled?}
    B -->|Yes| C[Find appointments within offset]
    C --> D[Send reminder via WhatsApp/SMS]
    D --> E[Log AutomationRun]
    A --> F{Surveys enabled?}
    F -->|Yes| G[Find resolved conversations > 24h]
    G --> H[Send satisfaction survey]
    H --> E
    A --> I{Ticket notifications?}
    I -->|Yes| J[Check status changes]
    J --> K[Notify patient]
    K --> E
```

## 11. WebSocket Real-Time Events

```mermaid
flowchart LR
    A[Backend Action] --> B[hub.publish]
    B --> C{Event Type}
    C --> D[conversation.updated]
    C --> E[governance.updated]
    C --> F[settings.updated]
    D --> G{Has conversations.view?}
    G -->|Yes| H[Deliver to WS client]
    E --> I{Has governance.manage?}
    I -->|Yes| H
    F --> J{Has settings.manage?}
    J -->|Yes| H
```

## 12. Backup Process

```mermaid
flowchart TD
    A[Create Backup] --> B{Key configured?}
    B -->|No| C[Error]
    B -->|Yes| D[Export database]
    D --> E[Encrypt with Fernet]
    E --> F[Calculate SHA256]
    F --> G[Save BackupRecord]
    G --> H[Verify: decrypt + check hash]
    H -->|OK| I[Status: verified]
    H -->|Fail| J[Status: failed]
```
