# 12 — Design System Tokens

All design tokens are defined as CSS custom properties in `frontend/src/index.css`. The application uses a custom property system rather than raw Tailwind classes, with Tailwind's `slate-*` classes overridden to route through tokens.

---

## Color Tokens

### Light Mode (`:root`)

| Token | Value | Usage |
|-------|-------|-------|
| `--brand` | `#0f766e` | Primary brand color (teal 700, WCAG AA 5.5:1 on white) |
| `--brand-bg` | `#f0fdfa` | Brand tinted background for active states |
| `--canvas` | `#f8fafc` | Page background |
| `--surface` | `#ffffff` | Card/panel background |
| `--surface-2` | `#f1f5f9` | Table headers, secondary surfaces |
| `--ink` | `#0f172a` | Primary text |
| `--ink-2` | `#334155` | Secondary text |
| `--ink-3` | `#475569` | Tertiary text (labels) |
| `--muted` | `#64748b` | Muted text (4.8:1 contrast) |
| `--subtle` | `#94a3b8` | Subtle elements, placeholders |
| `--line` | `#e2e8f0` | Borders |
| `--line-2` | `#cbd5e1` | Hover borders, dividers |
| `--success` | `#059669` | Success indicators |
| `--warning` | `#d97706` | Warning indicators |
| `--danger` | `#dc2626` | Error/danger indicators |

### Dark Mode (`.dark`)

| Token | Value | Usage |
|-------|-------|-------|
| `--brand` | `#14b8a6` | Brand teal 400 (lighter for dark bg) |
| `--brand-bg` | `#042f2e` | Brand tinted dark background |
| `--canvas` | `#0a0f1a` | Dark page background |
| `--surface` | `#111827` | Dark card background |
| `--surface-2` | `#1e293b` | Dark table headers |
| `--ink` | `#f1f5f9` | Light primary text |
| `--ink-2` | `#cbd5e1` | Light secondary text |
| `--ink-3` | `#94a3b8` | Light tertiary text |
| `--muted` | `#94a3b8` | Muted text |
| `--subtle` | `#475569` | Subtle elements |
| `--line` | `#1e293b` | Dark borders |
| `--line-2` | `#334155` | Dark hover borders |
| `--success` | `#34d399` | Bright success for dark mode |
| `--warning` | `#fbbf24` | Bright warning for dark mode |
| `--danger` | `#f87171` | Bright danger for dark mode |

---

## Spacing & Sizing Tokens

| Token | Value | Usage |
|-------|-------|-------|
| `--radius` | `8px` | Default border radius (cards, inputs, buttons) |
| `--shadow-sm` | `0 1px 2px rgba(0,0,0,.04)` | Subtle elevation for cards |

### Component Heights
| Component | Height |
|-----------|--------|
| Button (md) | 36px |
| Button (sm) | 28px |
| Input / Select | 36px |
| Nav link | 34px |
| Table row | ~44px (via padding) |
| Topbar | 56px |
| Sidebar width | 256px |

### Spacing Conventions
| Context | Value |
|---------|-------|
| Page header margin-bottom | 20px |
| Tab row margin-bottom | 20px |
| Card padding | 16px |
| Stat card padding | 16px |
| Grid gap (stat cards) | 16px |
| Form field gap | 4px (label to input) |
| Section gap | 24px |

---

## Typography

| Element | Size | Weight | Color |
|---------|------|--------|-------|
| h1 (page title) | 1.25rem (20px) | 600 | `var(--ink)` |
| Stat value | 1.5rem (24px) | 600 | `var(--ink)` |
| Body text | 0.875rem (14px) | 400 | `var(--ink)` |
| Secondary text | 0.875rem (14px) | 400 | `var(--ink-2)` |
| Label text | 0.8125rem (13px) | 500 | `var(--ink-3)` |
| Small/caption | 0.75rem (12px) | 400 | `var(--muted)` |
| Badge text | 0.6875rem (11px) | 500 | Tone-dependent |
| Table header | 0.6875rem (11px) | 600 | `var(--muted)` |
| Nav link | 0.8125rem (13px) | 500 | `var(--ink-2)` |
| Nav link active | 0.8125rem (13px) | 600 | `var(--brand)` |

### Font Stack
```css
font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
```
(Inherited from Tailwind's default sans-serif stack)

---

## Tailwind Override Layer

The CSS includes a utility override layer that maps Tailwind `slate-*` classes to design tokens:

```css
/* Text colors */
.text-slate-900 { color: var(--ink) }
.text-slate-800 { color: var(--ink) }
.text-slate-700 { color: var(--ink-2) }
.text-slate-600 { color: var(--ink-3) }
.text-slate-500 { color: var(--muted) }
.text-slate-400 { color: var(--subtle) }

/* Backgrounds */
.bg-slate-50  { background: var(--canvas) }
.bg-slate-100 { background: var(--surface-2) }
.bg-slate-200 { background: var(--line) }
.bg-slate-800 { background: var(--surface) }
.bg-slate-900 { background: var(--canvas) }

/* Borders */
.border-slate-200 { border-color: var(--line) }
.border-slate-300 { border-color: var(--line-2) }
.border-slate-700 { border-color: var(--line) }
```

This ensures all Tailwind slate classes respect the dark mode toggle automatically.

---

## Component Token Usage

### Button Variants
| Variant | Background | Text | Border |
|---------|-----------|------|--------|
| Primary | `var(--brand)` | `#fff` | none |
| Danger | `var(--danger)` | `#fff` | none |
| Ghost | transparent | `var(--ink-2)` | 1px `var(--line)` |

### Badge Tone Colors
| Tone | Light BG | Light Text | Dark BG | Dark Text |
|------|----------|-----------|---------|----------|
| success | `#dcfce7` | `#166534` | `rgba(16,185,129,0.15)` | `#6ee7b7` |
| warning | `#fef9c3` | `#854d0e` | `rgba(245,158,11,0.15)` | `#fbbf24` |
| danger | `#fee2e2` | `#991b1b` | `rgba(244,63,94,0.15)` | `#fca5a5` |
| info | `#dbeafe` | `#1e40af` | `rgba(59,130,246,0.15)` | `#93c5fd` |
| default | `var(--surface-2)` | `var(--ink-3)` | (same) | (same) |
| brand | `var(--brand-bg)` | `var(--brand)` | (same) | (same) |

### Chart Colors
```typescript
// General palette (8 colors, cycled for multi-series)
const PALETTE = ["#3b82f6","#14b8a6","#8b5cf6","#f59e0b","#f43f5e","#10b981","#0ea5e9","#f97316"];

// Semantic channel colors
const CH_COLOR = { whatsapp:"#25d366", webchat:"#3b82f6", sms:"#8b5cf6", voice:"#f59e0b" };

// Semantic status colors
const STS_COLOR = { open:"#3b82f6", needs_human:"#f59e0b", resolved:"#10b981", escalated:"#f43f5e",
                    closed:"#64748b", ai_handling:"#14b8a6", human_handling:"#0ea5e9", awaiting_human:"#f97316" };
```

---

## Dark Mode Implementation

- Toggle: `.dark` class on `<html>` element
- Persisted in `localStorage` as `dark` key
- Toggle button in topbar (Sun/Moon icon)
- All tokens swap values via `.dark { ... }` override block
- Tailwind slate overrides ensure consistent dark mode across all components
- Charts use fixed hex colors (no token swapping) — they remain readable on both backgrounds

---

## CSS Architecture

### File Structure
Single CSS file: `frontend/src/index.css`

### Layer Order
1. Tailwind `@tailwind base` / `utilities` / `components`
2. `:root` token definitions
3. `.dark` token overrides
4. Base element styles (`body`, `h1`, `input`, etc.)
5. Component classes (`.btn`, `.card`, `.field-base`, `.tab-row`, `.badge`, `.stat`, `.page-hdr`, etc.)
6. Layout classes (`.sidebar`, `.topbar`, `.main-content`)
7. Animation keyframes (`slide-in`, `pulse-ring`)
8. Tailwind slate override utilities

### Key CSS Classes
| Class | Purpose |
|-------|---------|
| `.page-hdr` | Page header: flex row, title + actions, mb-20px |
| `.card` | Card container: surface bg, border, radius, padding |
| `.field-base` | Form input base: height 36px, border, radius, focus ring |
| `.btn` | Button base: height 36px, padding, radius, font weight 500 |
| `.btn-primary` | Primary button: brand bg, white text |
| `.btn-danger` | Danger button: danger bg, white text |
| `.btn-ghost` | Ghost button: transparent bg, border |
| `.btn-sm` | Small button: height 28px, smaller padding/font |
| `.badge` | Badge: inline-flex, small font, rounded-full, tone colors |
| `.stat` | Stat card: card + specific stat layout |
| `.tab-row` | Tab container: flex, bottom border, mb-20px |
| `.tab-row button` | Tab button: padding, border-bottom indicator |
| `.sidebar` | Sidebar: fixed left, 256px, full height |
| `.topbar` | Topbar: fixed top, height 56px, border-bottom |
