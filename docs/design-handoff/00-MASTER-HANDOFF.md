# MICEI AI Contact Centre — Design Handoff Master Document

**Purpose:** Complete application extraction for external UI/UX redesign via Google Stitch and Figma.

**Date:** 18 December 2026

**Constraint:** This is a documentation-only extraction. No business logic, backend services, database models, or operational workflows have been modified.

---

## Document Index

| # | Document | Description | Key Contents |
|---|----------|-------------|--------------|
| 01 | [Application Overview](01-application-overview.md) | Product identity, tech stack, security | Stack, modes, auth, entry points |
| 02 | [Module Inventory](02-module-inventory.md) | Frontend/backend module catalogue | 8 page files, 9 route modules, 45+ DB models |
| 03 | [Route Inventory](03-route-inventory.md) | Every frontend and API route | 38 frontend routes, 100+ API endpoints |
| 04 | [User Roles](04-user-roles.md) | Roles, permissions, personas | 14 roles, 32 permissions, auth flow |
| 05 | [Navigation Architecture](05-navigation-architecture.md) | Sidebar, topbar, routing | 6 sections, search dialog, mobile |
| 06 | [Screen Specifications](06-screen-specifications.md) | Every screen's layout & components | 38 screens with data sources |
| 07 | [Business Workflows](07-business-workflows.md) | State machines & process flows | 12 Mermaid diagrams |
| 08 | [Unified Inbox](08-unified-inbox.md) | Inbox deep-dive | 3-panel layout, messaging, tags, saved replies |
| 09 | [Dashboard & Analytics](09-dashboard-analytics.md) | Charts, KPIs, analytics | 6 stat cards, 6 charts, color constants |
| 10 | [Marketing & Campaigns](10-marketing-campaigns.md) | Campaigns, newsletters, broadcasts | 4 marketing modules, status workflows |
| 11 | [Component Inventory](11-component-inventory.md) | Shared UI components | 14 components with props/styles |
| 12 | [Design Tokens](12-design-tokens.md) | CSS custom properties | Colors, spacing, typography, dark mode |
| 13 | [UX Writing Audit](13-ux-writing-audit.md) | Bilingual text analysis | EN/FR coverage, gaps, tone |
| 14 | [API Contracts](14-api-contracts.md) | Frontend-to-backend API shapes | Every endpoint with request/response |
| 15 | [Implementation Status](15-implementation-status.md) | Feature maturity matrix | 70 features classified |
| 16 | [Visual QA Findings](16-visual-qa.md) | UI quality issues | 21 findings across 5 categories |
| 17 | [Preservation Checklist](17-preservation-checklist.md) | Functional requirements | 80+ checkboxes, verification plan |
| 18 | [Screenshot Index](18-screenshot-index.md) | Screenshot capture guide | 56 screens, manual + automated capture |

---

## Quick Reference

### Technology Stack
- **Frontend:** React 18 + TypeScript + Vite + Tailwind v3
- **Backend:** FastAPI + SQLAlchemy 2.0 + SQLite
- **State:** TanStack Query v5
- **Charts:** Recharts 2.13.x
- **Icons:** Lucide React
- **Real-time:** WebSocket
- **Auth:** JWT + scrypt + TOTP MFA

### Application Scale
| Metric | Count |
|--------|-------|
| Frontend routes | 38 |
| Backend API endpoints | 100+ |
| Database models | 45+ |
| Shared UI components | 14 |
| Design tokens (CSS custom properties) | 30+ |
| Permissions | 32 |
| Roles | 14 |
| Navigation sections | 6 |
| Frontend page files | 8 |
| Backend route files | 9 |
| Total frontend lines | ~4,000 |
| Total backend lines | ~5,000 |

### Brand Colors
| Token | Light | Dark |
|-------|-------|------|
| Brand | `#0f766e` (teal 700) | `#14b8a6` (teal 400) |
| Canvas | `#f8fafc` | `#0a0f1a` |
| Surface | `#ffffff` | `#111827` |
| Ink | `#0f172a` | `#f1f5f9` |

### Key Design Decisions
1. **Custom components only** — no external UI library (shadcn, MUI, etc.)
2. **CSS custom properties** — not raw Tailwind classes for theming
3. **Hash-based routing** — no React Router dependency
4. **Permission-driven UI** — nav items, buttons, tabs hidden per role
5. **Bilingual** — EN primary, FR via dictionary lookup
6. **Healthcare domain** — ophthalmology hospital in Cameroon
7. **XAF currency** — CFA franc formatting throughout
8. **Africa/Douala timezone** — WAT (UTC+1)

### Critical Preservation Rules
1. All 38 routes must exist and render correct content
2. All API calls must use identical endpoints and shapes
3. JWT auth flow must remain unchanged
4. Permission enforcement must match current behavior
5. Dark mode must work via `.dark` class toggle
6. WebSocket protocol must use `bearer` subprotocol
7. Report exports must trigger browser downloads (CSV/XLSX/PDF)
8. Saved replies must respect language (EN/FR body)
9. Four-eyes rule must be enforced in knowledge document approval
10. Currency formatting must use `fr-CM` locale for XAF

---

## For the Redesign Team

### What You're Redesigning
The **entire frontend visual layer**: layout, spacing, typography, colors, component styling, responsive behavior, animations, and information architecture. The backend API and all business logic remain untouched.

### What You Must NOT Change
- API endpoint paths, request/response shapes, or authentication mechanism
- Business workflow state machines (document lifecycle, ticket lifecycle, etc.)
- Permission model (which roles see which features)
- Data model or database schema
- Core feature set (all 70 features must remain functional)

### Recommended Starting Points
1. Read [01-Application Overview](01-application-overview.md) for context
2. Read [12-Design Tokens](12-design-tokens.md) for the current visual system
3. Read [06-Screen Specifications](06-screen-specifications.md) for every screen
4. Read [16-Visual QA Findings](16-visual-qa.md) for known issues to fix
5. Capture screenshots using [18-Screenshot Index](18-screenshot-index.md) guide
6. Use [17-Preservation Checklist](17-preservation-checklist.md) to verify your redesign

### Figma / Google Stitch Setup
- Create component library matching the 14 shared components
- Set up design tokens as Figma variables (see doc 12)
- Create frames for all 38 routes at 1440px and 375px breakpoints
- Include both light and dark mode variants
- Reference the chart constants for data visualization design
