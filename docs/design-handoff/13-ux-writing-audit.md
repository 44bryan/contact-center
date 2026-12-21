# 13 — UX Writing Audit (EN/FR)

## Bilingual Architecture

The application supports English (default) and French via a translation system in `frontend/src/lib/app.tsx`. The language toggle is in the topbar and persists via `localStorage`.

### Translation Mechanism
```typescript
// In lib/app.tsx
const FR: Record<string, string> = {
  "Overview": "Vue d'ensemble",
  "Inbox": "Boite de reception",
  "Contacts": "Contacts",
  ...
};

// Usage: t("Overview") returns "Vue d'ensemble" when lang=fr
function t(key: string): string {
  return lang === "fr" ? (FR[key] || key) : key;
}
```

### Translation Coverage
The French dictionary in `lib/app.tsx` contains ~40 translated strings. Many UI strings are **NOT** translated — they fall back to English.

---

## Navigation Labels (EN/FR)

### Section Headers
| English | French | Status |
|---------|--------|--------|
| Workspace | Espace de travail | Translated |
| Patient Engagement | Engagement Patient | Translated |
| Marketing | Marketing | Same in both |
| AI & Automation | IA & Automatisation | Translated |
| Intelligence | Intelligence | Same in both |
| Administration | Administration | Same in both |

### Nav Item Labels
| English | French | Translated? |
|---------|--------|-------------|
| Overview | Vue d'ensemble | Yes |
| Inbox | Boite de reception | Yes |
| Calls | Appels | Yes |
| Tickets | Tickets | Yes (same) |
| Notifications | Notifications | Yes (same) |
| Contacts | Contacts | Yes (same) |
| Appointments | Rendez-vous | Yes |
| Feedback | Retours patients | Yes |
| Outreach | Sensibilisation | Yes |
| Referrals | Orientations | Yes |
| QA Scorecards | Fiches QA | Yes |
| Workforce | Effectifs | Yes |
| SLA Policies | Politiques SLA | Yes |
| Campaigns | Campagnes | Yes |
| Newsletters | Lettres d'info | Yes |
| WhatsApp | WhatsApp | Same |
| Web Chat | Chat Web | Yes |
| AI Agents | Agents IA | Yes |
| Knowledge Base | Base de connaissances | Yes |
| Automation | Automatisation | Yes |
| Workflows | Flux de travail | Yes |
| Playground | Bac a sable | Yes |
| Providers | Fournisseurs | Yes |
| Governance | Gouvernance | Yes (same) |
| Reports | Rapports | Yes |
| Costs | Couts | Yes |
| Sentiment | Sentiment | Same |
| BI Assistant | Assistant BI | Yes |
| Integrations | Integrations | Yes (same) |
| Services & Pricing | Services et tarifs | Yes |
| Users & Roles | Utilisateurs et roles | Yes |
| Audit Logs | Journaux d'audit | Yes |
| System Health | Sante systeme | Yes |
| Backups | Sauvegardes | Yes |
| Settings | Parametres | Yes |
| My Account | Mon compte | Yes |

---

## Common UI Text Strings

### Buttons
| English | French | Context |
|---------|--------|---------|
| Save | Enregistrer | Form save |
| Cancel | Annuler | Form cancel |
| Create | Creer | Create new entity |
| Delete | Supprimer | Delete entity |
| Edit | Modifier | Edit entity |
| Submit | Soumettre | Submit for review |
| Approve | Approuver | Approve entity |
| Close | Fermer | Close panel/dialog |
| Search | Rechercher | Search action |
| Sign in | Se connecter | Login |
| Sign out | Se deconnecter | Logout |

### Status Labels
| English | French | Translated? |
|---------|--------|-------------|
| Open | Ouvert | Partial |
| Closed | Ferme | Partial |
| Resolved | Resolu | Partial |
| Draft | Brouillon | Partial |
| Published | Publie | Partial |
| Pending | En attente | Partial |
| Active | Actif | Partial |
| Archived | Archive | Partial |

**Note:** Many status labels are rendered via the Badge component and NOT translated — they appear in English regardless of language setting. This is a gap.

---

## Page-Level Text (Untranslated)

The following page content is **English only** and would need translation for full FR support:

### Dashboard
- Stat card labels: "Total Conversations", "Open Threads", "Avg Response Time", "Resolution Rate", "Est. AI Cost", "Resolved by Human"
- Chart titles and axis labels
- Tooltip content

### Inbox
- "Take Over", "Release to AI", "Resolve" buttons
- "Internal Note" toggle
- "No conversations" empty state
- Saved replies picker labels

### Knowledge Base
- Category names (21 categories, all in English)
- Status transition labels
- Document form labels

### All Pages
- Table column headers
- Form field labels
- Error messages
- Empty state messages
- Confirmation dialogs

---

## Content Patterns

### Naming Conventions
| Pattern | Example | Usage |
|---------|---------|-------|
| Entity reference | `REF-20261218-ABC1` | Referrals |
| Entity reference | `TCK-20261218-XYZ2` | Tickets |
| Entity reference | `APT-20261218-DEF3` | Appointments |
| Date format | `2026-12-18` (ISO) | API and display |
| Time format | `09:00` (24h) | Appointment slots |
| Currency | `12,500 FCFA` | Prices (fr-CM locale) |
| Phone | `+237...` | Cameroon numbers |

### Error Messages (Backend)
| Context | Message |
|---------|---------|
| Auth | "Invalid email or password" |
| Auth | "Account temporarily locked" |
| Auth | "Invalid MFA code" |
| Permission | "You do not have permission to perform this action" |
| Not found | "{Model} not found" |
| Conflict | "Conversation is already resolved" |
| Conflict | "Another agent handles this conversation" |
| Validation | "Enter a message" |
| Validation | "Password must be at least 10 characters" |
| Validation | "A reason is required to disable AI responses" |
| Knowledge | "Four-eyes rule: a document cannot be approved by its author" |
| Knowledge | "Duplicate content: identical to existing document '{title}'" |
| Pricing | "An amount is required unless the price is set after individual assessment" |
| Ticket | "Document the resolution before resolving or closing a ticket" |
| WebChat | "Consent to the privacy notice is required to start a chat" |
| Rate limit | "Too many chat sessions from this address" |

### Tone & Voice
- **Professional:** Clinical healthcare context, no casual language
- **Direct:** Short, action-oriented labels
- **Consistent:** Entity names always capitalized (Conversation, Ticket, Document)
- **Bilingual gap:** Backend error messages are English-only; frontend labels are ~70% translated to French

---

## Recommendations for Redesign

1. **Complete FR translations:** Currently ~40 strings translated, but hundreds of UI labels, button texts, table headers, and error messages remain English-only
2. **Backend error localization:** Error messages should be returned with i18n keys, not hardcoded English strings
3. **Date/time formatting:** Should use locale-aware formatting (`Intl.DateTimeFormat`) consistently
4. **Accessibility:** Labels need `aria-label` attributes for screen readers, especially for icon-only buttons
5. **Knowledge categories:** 21 categories are English-only — need FR equivalents
6. **Status labels in badges:** Should be translated contextually, not displayed as raw enum values
