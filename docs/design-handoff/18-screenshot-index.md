# 18 — Screenshot Index

## Status

**Screenshots could not be captured automatically.** The extraction was performed via source code analysis only — the application was not running during this audit, and no browser automation tools are available in this environment.

---

## Manual Screenshot Capture Guide

To capture reference screenshots for the redesign team, follow this procedure:

### Setup
1. Start the backend: `cd backend && uvicorn app.main:app --reload`
2. Start the frontend: `cd frontend && npm run dev`
3. Open `http://localhost:5173` in Chrome
4. Login with `admin@micei.local` / `ChangeMe-Demo-2026`
5. Set browser window to 1440x900 for desktop captures

### Recommended Screenshot List

Each screenshot should be captured in both **light mode** and **dark mode**.

#### Authentication
| # | Screen | Route/Action | Notes |
|---|--------|-------------|-------|
| 1 | Login page | `/` (logged out) | Empty form state |
| 2 | Login error | `/` | After invalid credentials |
| 3 | MFA prompt | `/` | After valid credentials with MFA enabled |

#### Workspace
| # | Screen | Route | Notes |
|---|--------|-------|-------|
| 4 | Dashboard (7d) | `#overview` | Default state with charts loaded |
| 5 | Dashboard (30d) | `#overview` | 30-day view to show chart density |
| 6 | Inbox - list view | `#inbox` | With multiple conversations |
| 7 | Inbox - thread open | `#inbox` | Select a conversation to show 3-panel layout |
| 8 | Inbox - internal note | `#inbox` | Toggle note mode in composer |
| 9 | Inbox - saved replies | `#inbox` | Open saved replies picker |
| 10 | Calls - active call | `#calls` | Start a simulated call |
| 11 | Tickets - list | `#tickets` | With filter tabs visible |
| 12 | Tickets - detail | `#tickets` | Select a ticket to show side panel |
| 13 | Notifications | `#notifications` | With unread items |

#### Patient Engagement
| # | Screen | Route | Notes |
|---|--------|-------|-------|
| 14 | Contacts - directory | `#contacts` | With search applied |
| 15 | Contacts - detail | `#contacts` | Select contact to show timeline |
| 16 | Appointments - list | `#appointments` | Default tab |
| 17 | Appointments - slots | `#appointments` | Switch to slots tab |
| 18 | Appointments - book | `#appointments` | Switch to booking tab |
| 19 | Feedback | `#feedback` | Star distribution visible |
| 20 | Outreach | `#outreach` | Event list |
| 21 | Referrals | `#referrals` | Stats cards + list |
| 22 | QA Scorecards | `#qa` | Evaluation form open |
| 23 | Workforce | `#workforce` | Agent availability |
| 24 | SLA Policies | `#sla` | Policy list |

#### Marketing
| # | Screen | Route | Notes |
|---|--------|-------|-------|
| 25 | Campaigns | `#campaigns` | List with status badges |
| 26 | Campaigns - create | `#campaigns` | Create form open |
| 27 | Newsletters | `#newsletters` | List view |
| 28 | WhatsApp Broadcasts | `#wa-broadcasts` | Templates + broadcasts tabs |
| 29 | Web Chat config | `#webchat` | Toggle + embed snippet |

#### AI & Automation
| # | Screen | Route | Notes |
|---|--------|-------|-------|
| 30 | AI Agents | `#agents` | Card grid with one agent expanded |
| 31 | Knowledge Base - docs | `#knowledge` | Document list tab |
| 32 | Knowledge Base - add | `#knowledge` | Add document tab |
| 33 | Knowledge Base - test | `#knowledge` | Retrieval test with results |
| 34 | Automation | `#automation` | Settings + run history |
| 35 | Workflows | `#workflows` | List view |
| 36 | Playground | `#playground` | With conversation visible |
| 37 | Providers | `#providers` | Provider table |
| 38 | Governance | `#governance` | Kill switch state |

#### Intelligence
| # | Screen | Route | Notes |
|---|--------|-------|-------|
| 39 | Reports | `#reports` | Table preview with export buttons |
| 40 | Costs | `#costs` | Budget utilization visible |
| 41 | Sentiment | `#sentiment` | Charts loaded |
| 42 | BI Assistant | `#bi-assistant` | Chat interface |
| 43 | Integrations | `#integrations` | Card grid |

#### Administration
| # | Screen | Route | Notes |
|---|--------|-------|-------|
| 44 | Services | `#services` | Service list with pricing expanded |
| 45 | Users | `#users` | User table with role dropdown |
| 46 | Audit Logs | `#audit` | Log entries visible |
| 47 | System Health | `#health` | Component status grid |
| 48 | Backups | `#backups` | Backup list |
| 49 | Settings | `#settings` | Settings form |
| 50 | Account | `#account` | MFA section |

#### Special States
| # | Screen | Description | Notes |
|---|--------|-------------|-------|
| 51 | Mobile - sidebar drawer | 375px viewport | Hamburger menu open |
| 52 | Mobile - inbox | 375px viewport | Single-panel conversation list |
| 53 | Search dialog | Desktop | Cmd+K overlay |
| 54 | Account dropdown | Desktop | User menu expanded |
| 55 | Empty state | Any list page | No data condition |
| 56 | Error state | Any page | API error display |

### Capture Instructions
1. Use Chrome DevTools > More Tools > Capture Screenshot (full page)
2. Name files: `{number}-{route}-{mode}.png` (e.g., `04-overview-light.png`)
3. Place in `docs/design-handoff/screenshots/`
4. Total expected: 56 screens x 2 modes = **112 screenshots**

### Alternative: Automated Capture
Use Playwright or Puppeteer with this script pattern:
```javascript
// Example Playwright script
const routes = ['#overview', '#inbox', '#calls', ...];
for (const route of routes) {
  await page.goto(`http://localhost:5173/${route}`);
  await page.waitForLoadState('networkidle');
  // Light mode
  await page.screenshot({ path: `screenshots/${route.slice(1)}-light.png`, fullPage: true });
  // Dark mode
  await page.evaluate(() => document.documentElement.classList.add('dark'));
  await page.screenshot({ path: `screenshots/${route.slice(1)}-dark.png`, fullPage: true });
  await page.evaluate(() => document.documentElement.classList.remove('dark'));
}
```
