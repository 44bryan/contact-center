# 09 — Dashboard & Analytics Specification

## 1. Overview Dashboard (`#overview`)

### Page Header
- Title: "Overview"
- Controls: Days selector (7/14/30 buttons), Channel filter dropdown (All, WhatsApp, WebChat, SMS, Voice)

### Stat Cards Row (6 cards)
Responsive grid: 3 cols desktop, 2 tablet, 1 mobile.

| Stat | Key | Format | Trend |
|------|-----|--------|-------|
| Total Conversations | total_conversations | Integer | Delta badge (green up / red down) |
| Open Threads | open_threads | Integer | Delta badge |
| Avg Response Time | avg_response_seconds | Duration (Xm Ys) | Delta badge (inverted: green = down) |
| Resolution Rate | resolution_rate | Percentage | Delta badge |
| Est. AI Cost | ai_cost_xaf | Currency (XAF) | Delta badge (inverted: green = down) |
| Resolved by Human | human_resolved | Integer | Delta badge |

**Delta:** Current period vs previous period of same length. API: `GET /analytics/comparison?days=N`

### Charts Grid (2x3)

#### Daily Conversation Volume
- **Type:** Recharts `AreaChart`
- **X:** Date, **Y:** Count
- **Fill:** `--brand` color with 20% opacity gradient
- **Stroke:** `--brand`

#### Channel Distribution
- **Type:** Recharts `PieChart`
- **Colors:** whatsapp: #25d366, webchat: #3b82f6, sms: #8b5cf6, voice: #f59e0b
- **Labels:** Custom renderLabel with percentage + channel name

#### Status Distribution
- **Type:** Horizontal `BarChart`
- **Colors:** open: #3b82f6, needs_human: #f59e0b, resolved: #10b981, escalated: #f43f5e

#### Top Intents
- **Type:** Horizontal `BarChart`
- **Colors:** PALETTE rotation, max 8 shown

#### Language Mix
- **Type:** `PieChart` donut (innerRadius=60%)

#### Escalation Reasons
- **Type:** Horizontal `BarChart`

### API
```
GET /api/v1/analytics/dashboard?days=7&channel=whatsapp
Response: {
  total_conversations, open_threads, avg_response_seconds,
  resolution_rate, ai_cost_xaf, human_resolved,
  daily_conversations: [{date, count}],
  by_channel: [{channel, count}],
  by_status: [{status, count}],
  by_intent: [{intent, count}],
  by_language: [{language, count}],
  escalation_reasons: [{reason, count}]
}
```

---

## 2. Cost Management (`#costs`)

### Page Header
- Title: "Cost Management"
- Days selector: 7, 14, 30, 90

### Cost Summary Cards
| Stat | Description |
|------|-------------|
| Total Estimated Cost | Sum of AI usage costs in XAF |
| Budget | Monthly budget (configurable) |
| Budget Utilization | Percentage bar |
| Cost per Conversation | Total / conversations |
| Provider Breakdown | List with individual costs |

### Daily Cost Chart
- **Type:** AreaChart, X=Date, Y=Cost (XAF)

### Cost Assumptions Table
Per-token pricing: provider, model, USD/M input tokens, USD/M output tokens, exchange rate.

### API
```
GET /api/v1/costs/summary?days=30
GET /api/v1/ai/usage
GET /api/v1/ai/providers
```

---

## 3. Sentiment Intelligence (`#sentiment`)

### Stat Cards
| Stat | Description |
|------|-------------|
| Total Analyzed | Count of analyzed conversations |
| Positive % | Positive sentiment percentage |
| Negative % | Negative sentiment percentage |
| Neutral % | Neutral sentiment percentage |

### Sentiment Trend Chart
- **Type:** AreaChart with 3 lines: Positive (green), Negative (red), Neutral (gray)

### Sentiment Distribution
- **Type:** PieChart — Positive (#10b981), Negative (#f43f5e), Neutral (#94a3b8), Mixed (#f59e0b)

### Recent Items Table
- Columns: conversation link, score, label badge, text snippet, timestamp

### API
```
GET /api/v1/sentiment/dashboard?days=30
```

---

## 4. BI Assistant (`#bi-assistant`)

Chat-style interface for natural language analytics queries.
- Chat input + AI response cards
- Suggested queries list
- **Status:** Stub — backend not fully wired

### API
```
POST /api/v1/analytics/bi-query  (planned)
```

---

## Chart Constants

### PALETTE (8 colors)
```typescript
["#3b82f6","#14b8a6","#8b5cf6","#f59e0b","#f43f5e","#10b981","#0ea5e9","#f97316"]
```

### Channel Colors
```typescript
{ whatsapp:"#25d366", webchat:"#3b82f6", sms:"#8b5cf6", voice:"#f59e0b" }
```

### Status Colors
```typescript
{ open:"#3b82f6", needs_human:"#f59e0b", resolved:"#10b981", escalated:"#f43f5e",
  closed:"#64748b", ai_handling:"#14b8a6", human_handling:"#0ea5e9", awaiting_human:"#f97316" }
```

### Recharts Config
- `ResponsiveContainer` for width adaptation
- Height: 300px main, 200px secondary
- CartesianGrid: `strokeDasharray="3 3"`
- Custom tooltip formatters for currency (XAF), percentage, duration
- `LabelList` on bar charts for value labels
