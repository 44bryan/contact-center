# 08 — Unified Inbox Specification

The Inbox is the primary workspace for contact centre agents. Three-panel layout for managing patient conversations across all channels.

## Layout

```
+-------------------+------------------------+------------------+
|  Conversation     |   Thread View          |  Contact         |
|  List Panel       |   (Messages)           |  Sidebar         |
|  (left, 320px)    |   (center, flex-1)     |  (right, 300px)  |
+-------------------+------------------------+------------------+
```

Mobile: Single panel with back navigation.

---

## Panel 1: Conversation List (Left)

### Header
- Search input: filters by contact name or phone
- Filter buttons: All | Open | Needs Human | Mine
- Channel filter dropdown: All, WhatsApp, WebChat, SMS, Voice

### Conversation Items
Each item displays:
- Contact name (bold if unread)
- Phone number (secondary text)
- Last message preview (truncated 140 chars)
- Channel icon (WhatsApp green, WebChat blue, SMS purple, Voice amber)
- Status badge: open (blue), needs_human (amber), resolved (green), escalated (red)
- Tags: inline colored pills
- Unread indicator: blue dot
- Timestamp: relative time
- Assigned agent avatar (if assigned)

### Sorting & Pagination
- By `updated_at` descending
- Infinite scroll or "Load more" button
- **API:** `GET /conversations?status=&channel=&q=&mine=&limit=50&offset=0`

---

## Panel 2: Thread View (Center)

### Thread Header
- Contact name + phone
- Channel badge + status badge
- Priority indicator
- **Action buttons:** Take Over, Release to AI, Resolve
- **Tag editor (ConvTags):** Inline tags with + button, add/remove, alphanumeric validation (`^[a-zA-Z0-9_ -]+$`)

### Message List
Bubbles differentiated by sender:

| Sender Type | Alignment | Style | Label |
|-------------|-----------|-------|-------|
| Patient (in) | Left | Surface bg, rounded | Contact name |
| AI (out, ai) | Right | Brand-tinted bg | "AI Agent" |
| Agent (out, agent) | Right | Brand bg, white text | Agent name |
| Internal Note (note) | Center | Amber dashed border | "Internal Note" |

Each bubble: body text, timestamp, delivery status (sent/delivered/read).

### Escalation Banners
Displayed inline at escalation point: reason, priority, status, timestamp. Amber warning style.

### Composer Bar (Bottom)
- Text input (auto-expanding textarea)
- Send button (primary)
- Internal Note toggle (amber border in note mode)
- **Saved Replies Picker:**
  - Bookmark icon opens dropdown
  - Search input filters by title/body
  - Scope filter: Personal, Department, Organization
  - Click inserts reply body (FR body when language=fr)
  - Tracks usage: `POST /saved-replies/{id}/use`
  - Only visible when agent owns the conversation

### Auto-behaviors
- Mark as read on thread open: `POST /conversations/{id}/read`
- WebSocket: new messages appear in real-time
- Auto-scroll to bottom on new message

---

## Panel 3: Contact Sidebar (Right)

### Contact Info
- Display name, phone, language badge, consent badge, identity verification, patient ref, tags

### Statistics
- Conversations count, Appointments count, Tickets count

### Unified Timeline
Merged chronological list (max 30):
- **Conversations:** channel icon, status, intent, date
- **Appointments:** reference, status, date
- **Tickets:** reference, kind, status, date

**API:** `GET /contacts/{id}` (returns stats + timeline)

---

## WhatsApp Simulator (Demo Mode)

Accessed from inbox or `#simulator`. Only in demo/sandbox.
- Phone input, name input, channel selector, message text, send button
- Shows AI reply + intent + language detected
- **API:** `POST /simulator/inbound`

---

## Data Models

### Conversation
```
id, channel, status, control, priority, assigned_user_id, agent_key,
last_intent, language, unread, is_test, is_synthetic, tags (JSON),
contact_id, created_at, updated_at
```

### Message
```
id, conversation_id, direction (in/out/note), sender_type (patient/ai/agent/system),
sender_user_id, body, delivery_status, meta (JSON), external_id, created_at
```

### Escalation
```
id, conversation_id, reason, priority, status, created_at
```

### ConversationTag
```
id, conversation_id, tag, created_by, created_at
```
Tags stored in normalized table AND synced to Conversation.tags JSON for fast filtering.
