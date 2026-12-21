# 05 — Navigation Architecture

## Sidebar Structure

The sidebar is the primary navigation element. It is a fixed-width left panel (256px desktop, full-screen drawer on mobile) with 6 collapsible sections.

### Layout
- **Desktop:** Fixed sidebar at left, `width: 256px`, `height: 100vh`, `overflow-y: auto`
- **Mobile:** Off-canvas drawer sliding from right (`right:0`, `slide-in` animation), toggled by hamburger button in topbar
- **Collapsed state:** Sections collapse/expand independently via chevron toggle
- **Active state:** Current route highlighted with `--brand` left border (3px) and `--brand-bg` background tint
- **Scroll:** Independent sidebar scroll, main content area scrolls separately

### Section Tree (from App.tsx NAV array)

```
SECTION 1: Workspace (LayoutDashboard icon)
  +-- Overview          #overview       BarChart3
  +-- Inbox             #inbox          MessageSquare
  +-- Calls             #calls          Phone
  +-- Tickets           #tickets        AlertTriangle
  +-- Notifications     #notifications  Bell (+ unread badge)

SECTION 2: Patient Engagement (Users icon)
  +-- Contacts          #contacts       Contact
  +-- Appointments      #appointments   Calendar
  +-- Feedback          #feedback       Star
  +-- Outreach          #outreach       Megaphone
  +-- Referrals         #referrals      UserPlus
  +-- QA Scorecards     #qa             ClipboardCheck
  +-- Workforce         #workforce      UserCog
  +-- SLA Policies      #sla            Timer

SECTION 3: Marketing (Target icon)
  +-- Campaigns         #campaigns      Rocket
  +-- Newsletters       #newsletters    Mail
  +-- WhatsApp          #wa-broadcasts  MessageCircle
  +-- Web Chat          #webchat        Globe

SECTION 4: AI & Automation (Bot icon)
  +-- AI Agents         #agents         Bot
  +-- Knowledge Base    #knowledge      BookOpen
  +-- Automation        #automation     Cog
  +-- Workflows         #workflows      GitBranch
  +-- Playground        #playground     FlaskConical
  +-- Providers         #providers      Server
  +-- Governance        #governance     Shield

SECTION 5: Intelligence (TrendingUp icon)
  +-- Reports           #reports        FileText
  +-- Costs             #costs          DollarSign
  +-- Sentiment         #sentiment      Heart
  +-- BI Assistant      #bi-assistant   Sparkles
  +-- Integrations      #integrations   Plug

SECTION 6: Administration (Settings icon)
  +-- Services & Pricing #services      Stethoscope
  +-- Users & Roles     #users          Users
  +-- Audit Logs        #audit          FileSearch
  +-- System Health     #health         Activity
  +-- Backups           #backups        HardDrive
  +-- Settings          #settings       Settings
  +-- My Account        #account        CircleUser
```

### Permission Filtering
Nav items are filtered by `useApp().can(permission)`. If the user lacks the required permission for all items in a section, the section header is hidden. Each nav item specifies a `perm` string.

### Notification Badge
The Notifications nav item shows an unread count badge (red circle with count) fetched from `GET /api/v1/notifications?unread_only=true`. Updates via WebSocket events and periodic poll.

## Topbar
- **Left:** Brand mark (MICEI SVG logo) + "MICEI" text
- **Center:** Breadcrumb showing current section > current page
- **Right:** Search button (opens Cmd+K dialog), dark mode toggle (Sun/Moon), language toggle (EN/FR), user avatar + dropdown
- **Mobile:** Hamburger menu button replaces the sidebar

### User Dropdown Menu
- User name and email
- Role badge
- "My Account" link
- "Sign out" button

## Search Dialog (Cmd+K / Ctrl+K)
- Modal overlay triggered by keyboard shortcut or search button
- Searches across nav items by label
- Keyboard navigable (arrow keys + Enter)
- Escape closes

## Routing Implementation
- **Hash-based:** `window.location.hash` parsed in `App.tsx`
- **No React Router** — custom `useEffect` on `hashchange` event
- Route resolution: `NAV.flatMap(s => s.items).find(i => i.to === hash)`
- Default route: `#overview` (Dashboard)
- Login page shown when no JWT token in sessionStorage
- **Lazy loading:** Page components imported via `React.lazy()` with chunk splitting per page file

## Mobile Responsive Behavior
- Breakpoint: `768px` (md)
- Below 768px: Sidebar hidden, topbar shows hamburger, drawer slides from right
- Drawer closes on nav item click or outside tap
- Main content goes full-width
