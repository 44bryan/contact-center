# UI/UX Reference Research — MICEI Contact Centre

## Design System References

### 1. Tremor (tremor.so)
- **Applied to:** KPI stat cards, dashboard data visualization
- **Key patterns adopted:**
  - Minimal stat cards: label above, large value, optional trend hint below
  - No decorative backgrounds or colored strips on cards
  - 1px borders, subtle hover elevation (`shadow-xs`)
  - Tabular-nums for numeric values
  - Neutral icon treatment (muted color, small size)

### 2. Shadcn/ui (ui.shadcn.com)
- **Applied to:** Form controls, buttons, dialogs, component primitives
- **Key patterns adopted:**
  - CSS custom property design tokens (not hardcoded colors)
  - `radius-sm` (6px) for buttons/inputs, consistent across all controls
  - Ghost variant buttons with transparent background
  - Dialog with backdrop blur and slide-in animation
  - Field components with label + hint pattern

### 3. Linear (linear.app)
- **Applied to:** Sidebar navigation, overall information density
- **Key patterns adopted:**
  - Dark navy sidebar with muted group labels (9px uppercase)
  - Background-only active state (no left-border indicator)
  - Compact nav links (30px height, 12px font)
  - Teal accent for active icon only
  - Collapsed mode with icon-only centered layout
  - Keyboard shortcut hints in search pill

### 4. Stripe Dashboard (dashboard.stripe.com)
- **Applied to:** Tab navigation, table design, page headers
- **Key patterns adopted:**
  - Underline tabs with ink-color active state (not brand blue)
  - Compact tables with uppercase column headers (11px, 500 weight)
  - First column emphasized (ink color, 500 weight)
  - Sortable columns with subtle arrow indicators
  - Page headers: 1rem h1, 600 weight, minimal subtitle

### 5. Intercom (intercom.com)
- **Applied to:** Unified Inbox / conversation panel
- **Key patterns adopted:**
  - 3-panel layout: list | thread | contact sidebar
  - Active conversation highlighted with left inset shadow
  - Message bubbles with sender type labels
  - Compact message styling (10px radius, 13px font)
  - Channel dot indicators (color-coded per channel)

### 6. Genesys Cloud CX
- **Applied to:** Agent availability, real-time status
- **Key patterns adopted:**
  - Topbar availability selector (dropdown)
  - Notification badge on bell icon
  - System alert banners (offline, AI disabled)
  - Mode banners (demo/sandbox/production)

### 7. Power BI / Metabase
- **Applied to:** Dashboard charts, analytics layout
- **Key patterns adopted:**
  - Area charts with subtle fill gradient
  - Dashed grid lines for visual separation
  - Compact tooltips (12px font, 1px border, 6px radius)
  - Donut charts for categorical distribution
  - Horizontal bar charts for ranked data

### 8. Brevo (brevo.com)
- **Applied to:** Campaign, newsletter, and broadcast pages (stubs)
- **Key patterns adopted:**
  - Card-based campaign listing
  - Status badges with semantic colors
  - Action buttons in card headers

## Color System Rationale

| Token | Light | Dark | Rationale |
|-------|-------|------|-----------|
| `--brand` | `#0f766e` | `#14b8a6` | Teal — medical/professional, passes WCAG AA on white (5.5:1) |
| `--canvas` | `#f8fafc` | `#0a0f1a` | Near-white / deep navy — reduces eye strain |
| `--surface` | `#ffffff` | `#111827` | Card/panel backgrounds |
| `--ink` | `#0f172a` | `#f1f5f9` | Primary text — maximum contrast |
| `--muted` | `#64748b` | `#64748b` | Secondary text — 4.8:1 on white |
| `--line` | `#e2e8f0` | `#1e293b` | Borders — subtle separation |

## Accessibility Standards (WCAG 2.2 AA)

Critical for ophthalmology hospital context:
- All text meets 4.5:1 contrast ratio minimum
- Interactive elements have visible focus rings (2px solid brand)
- `prefers-reduced-motion` respected globally
- Skip-to-content link for keyboard users
- `aria-label`, `aria-live`, `role` attributes on all interactive regions
- Touch targets minimum 40px on mobile
- Form inputs 1rem on mobile to prevent iOS zoom
