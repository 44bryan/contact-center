# 10 — Marketing, Campaigns & Newsletter Specification

## 1. Campaigns (`#campaigns`)

### Campaign List View
- Table: name, campaign_type badge, channel badge, status badge, created_at
- Status filter tabs: All, Draft, Pending, Approved, Scheduled, Sending, Completed, Cancelled
- Create button opens form

### Campaign Types
| Type | Description |
|------|-------------|
| `one_time` | Single execution |
| `recurring` | Repeating on schedule |
| `drip` | Multi-step sequential |

### Channels
WhatsApp, SMS, Email (selected independently)

### Status Transitions
```
draft -> pending_approval -> approved -> scheduled -> sending -> completed
draft -> cancelled
scheduled -> cancelled
```

### Create/Edit Form
| Field | Type | Validation |
|-------|------|------------|
| name | Text input | Required, 1-200 chars |
| description | Textarea | Max 2000 chars |
| campaign_type | Select | one_time / recurring / drip |
| channel | Select | whatsapp / sms / email |
| content | Textarea | Campaign message content |
| target_audience | Textarea | Audience description |
| scheduled_at | Datetime picker | Optional |

### Status Actions
| Action | Endpoint | Permission |
|--------|----------|------------|
| Submit | POST /campaigns/{id}/submit | settings.manage |
| Approve | POST /campaigns/{id}/approve | settings.manage |
| Schedule | POST /campaigns/{id}/schedule | settings.manage |
| Cancel | POST /campaigns/{id}/cancel | settings.manage |

### API
```
GET/POST   /api/v1/campaigns
GET/PUT    /api/v1/campaigns/{id}
POST       /api/v1/campaigns/{id}/submit|approve|schedule|cancel
```

---

## 2. Email Newsletters (`#newsletters`)

### Newsletter List View
- Table: subject, template badge, status badge, open_count, click_count, created_at

### Create/Edit Form
| Field | Type | Validation |
|-------|------|------------|
| subject | Text input | Required, 1-200 chars |
| template | Select | Template name |
| html_content | Textarea (tall) | HTML content editor |
| scheduled_at | Datetime picker | Optional |

### Statuses
```
draft -> scheduled -> sent | failed
```

### API
```
GET/POST  /api/v1/newsletters
GET/PUT   /api/v1/newsletters/{id}
```

---

## 3. WhatsApp Broadcasts (`#wa-broadcasts`)

### Tab Layout: Templates | Broadcasts

### Templates Tab (read-only)
- Table: name, language, status badge (pending/approved/rejected), category
- Synced from Meta Business Manager

### Broadcasts Tab
- Table: name, template, status badge, recipient_count, synced_at
- Create form: name, template selector, description

### Statuses
```
draft -> pending_approval -> approved -> scheduled -> sending -> completed
```

### API
```
GET    /api/v1/whatsapp/templates
GET/POST /api/v1/whatsapp/broadcasts
GET    /api/v1/whatsapp/broadcasts/{id}
```

---

## 4. Outreach Events (`#outreach`)

### Event List View
- Table: title, event_type badge, date, location, participant_count, status badge
- Event types: screening, vaccination, education, follow_up, other

### Create/Edit Form
| Field | Type | Validation |
|-------|------|------------|
| title | Text input | Required, 1-200 chars |
| event_type | Select | screening/vaccination/education/follow_up/other |
| description | Textarea | Max 2000 chars |
| location | Text input | Max 200 chars |
| event_date | Date picker | Required |
| max_participants | Number | Optional, min 1 |

### Event Statuses
```
planned -> active -> completed | cancelled
```

### API
```
GET/POST   /api/v1/outreach/events
GET/PUT    /api/v1/outreach/events/{id}
POST       /api/v1/outreach/events/{id}/participants
GET        /api/v1/outreach/events/{id}/participants
```

---

## Implementation Notes

### Delivery Status
- **Email:** Requires SMTP config (SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM)
- **WhatsApp:** Requires Meta Business API credentials
- **SMS:** Requires REST SMS gateway config
- All adapters written but need environment variables to go live

### Tracking
- Newsletters: `open_count`, `click_count` (incrementing counters)
- Campaigns: per-recipient status via `CampaignRecipient` model
- Broadcasts: delivery status synced from Meta webhook callbacks

### Database Models
```
Campaign:            id, name, description, campaign_type, channel, content,
                     target_audience, status, scheduled_at, sent_at, created_by
CampaignRecipient:   id, campaign_id, contact_id, status, sent_at
Newsletter:          id, subject, template, html_content, status,
                     open_count, click_count, scheduled_at, sent_at, created_by
WhatsAppTemplate:    id, name, language, status, category, components
WhatsAppBroadcast:   id, name, template_id, description, status,
                     recipient_count, synced_at, created_by
OutreachEvent:       id, title, event_type, description, location, event_date,
                     max_participants, status, participant_count, created_by
OutreachParticipant: id, event_id, contact_id, status, registered_at
```
