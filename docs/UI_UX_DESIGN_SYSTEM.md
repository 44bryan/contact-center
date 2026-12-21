# UI/UX Design System — MICEI Contact Centre

## Design Tokens

All tokens defined in `frontend/src/index.css` as CSS custom properties.

### Colors

| Token | Light | Dark | Usage |
|-------|-------|------|-------|
| `--brand` | `#0f766e` | `#14b8a6` | Primary actions, active states |
| `--brand-hover` | `#0d6960` | `#0d9488` | Button/link hover |
| `--brand-subtle` | `rgba(15,118,110,.08)` | `rgba(20,184,166,.1)` | Focus rings, tinted backgrounds |
| `--canvas` | `#f8fafc` | `#0a0f1a` | Page background |
| `--surface` | `#ffffff` | `#111827` | Card/panel background |
| `--surface-2` | `#f1f5f9` | `#1a2234` | Secondary surfaces, dark inputs |
| `--ink` | `#0f172a` | `#f1f5f9` | Primary text |
| `--ink-2` | `#1e293b` | `#e2e8f0` | Emphasized secondary text |
| `--ink-3` | `#475569` | `#94a3b8` | Table cell text, descriptions |
| `--muted` | `#64748b` | `#64748b` | Hints, timestamps, labels |
| `--subtle` | `#94a3b8` | `#475569` | Placeholders, disabled text |
| `--line` | `#e2e8f0` | `#1e293b` | Primary borders |
| `--line-2` | `#cbd5e1` | `#334155` | Hover/active borders |
| `--hover` | `#f1f5f9` | `#1e293b` | Row/item hover background |
| `--active-bg` | `rgba(15,118,110,.06)` | `rgba(13,148,136,.12)` | Selected item background |
| `--success` | `#15803d` | — | Positive states |
| `--warning` | `#d97706` | — | Warning states |
| `--danger` | `#dc2626` | — | Error/destructive states |
| `--info` | `#2563eb` | `#60a5fa` | Informational states |

### Shadows

| Token | Value | Usage |
|-------|-------|-------|
| `--shadow-xs` | `0 1px 2px rgba(15,23,42,.04)` | Buttons, inputs |
| `--shadow-sm` | `0 1px 3px rgba(15,23,42,.06)` | Elevated cards |
| `--shadow` | `0 2px 6px rgba(15,23,42,.06)` | Dropdowns |
| `--shadow-md` | `0 4px 12px rgba(15,23,42,.08)` | Popovers |
| `--shadow-lg` | `0 16px 40px rgba(15,23,42,.12)` | Dialogs |

### Radii

| Token | Value | Usage |
|-------|-------|-------|
| `--radius-xs` | `4px` | Focus rings, small badges |
| `--radius-sm` | `6px` | Buttons, inputs, cards, panels |
| `--radius` | `8px` | Search pill, login button |
| `--radius-lg` | `10px` | Dialogs |
| `--radius-xl` | `12px` | Reserved |

### Spacing

Based on 4px grid:
- Component padding: 8px, 10px, 12px, 14px, 16px, 20px, 24px
- Grid gaps: 8px (compact), 12px (default), 16px (sections), 20px (page)

### Typography

| Element | Size | Weight | Letter-spacing |
|---------|------|--------|----------------|
| h1 | 1.125rem (18px) | 600 | -0.015em |
| h2 | 0.875rem (14px) | 600 | -0.005em |
| h3 | 0.8125rem (13px) | 600 | — |
| Body | 14px | 400 | — |
| Button | 0.8125rem (13px) | 500 | 0.005em |
| Small button | 0.75rem (12px) | 500 | — |
| Table header | 11px | 500 | 0.03em (uppercase) |
| Table cell | 0.8125rem (13px) | 400 | — |
| Stat label | 0.6875rem (11px) | 500 | 0.02em |
| Stat value | 1.375rem (22px) | 600 | -0.025em |
| Nav link | 12px | 420 | — |
| Nav group | 9px | 600 | 0.08em (uppercase) |

Font stack: `"Inter", "Segoe UI", system-ui, -apple-system, sans-serif`

### Component Dimensions

| Component | Height/Size |
|-----------|-------------|
| Button (md) | min-height: 32px |
| Button (sm) | min-height: 28px |
| Input/Select | height: 34px |
| Topbar | 52px |
| Sidebar | 240px (expanded), 56px (collapsed) |
| Nav link | min-height: 30px |
| Stat icon | 24x24px |
| User avatar | 28px (topbar), 40px (account) |

### Motion

| Token | Value | Usage |
|-------|-------|-------|
| `--speed` | 120ms | Hover/focus transitions |
| `--speed-md` | 200ms | Dialog/drawer animations |
| `--ease` | `cubic-bezier(.16,1,.3,1)` | All transitions |

### Chart Colors

```
PALETTE: ["#3b82f6","#14b8a6","#8b5cf6","#f59e0b","#f43f5e","#10b981","#0ea5e9","#f97316"]
Channel: whatsapp=#25d366, webchat=#3b82f6, sms=#8b5cf6, voice=#f59e0b
Sentiment: positive=#0d9488, negative=#e11d48, neutral=#64748b, mixed=#d97706, uncertain=#94a3b8
```

## Shared Components (`frontend/src/components/ui.tsx`)

| Component | Props | Description |
|-----------|-------|-------------|
| `Button` | variant, size, className | Primary/secondary/danger/ghost |
| `Input` | standard HTML | Styled input |
| `Select` | standard HTML | Styled select |
| `Textarea` | standard HTML | Styled textarea |
| `Field` | label, hint, children | Label + control wrapper |
| `Card` | title, actions, children | Panel with optional header |
| `Badge` | children, tone | Auto-colored status badge (dark-aware) |
| `Stat` | label, value, hint, icon | KPI stat card |
| `PageHeader` | title, subtitle, actions | Page title + action bar |
| `Notice` | tone, children | Alert/info banner |
| `ErrorText` | error | Error message display |
| `QueryState` | q, empty, children | Loading/error/empty wrapper |
| `Table` | head, children | Sortable, filterable, paginated table |
| `Tabs` | tabs, value, onChange | Tab navigation |
| `ConfirmButton` | label, message, onConfirm | Button with confirmation dialog |

## Accessibility

- Focus: 2px solid `var(--brand)`, offset 2px
- Input focus: brand border + 3px brand-subtle ring
- Skip link: positioned off-screen, visible on focus
- Reduced motion: `prefers-reduced-motion` disables all animations
- Touch targets: 40px minimum on mobile
- Screen reader: `sr-only` class, aria-labels on all interactive elements
- Live regions: `role="alert"` on errors, `role="status"` on info
- Color contrast: all text passes WCAG AA 4.5:1 minimum
