# 11 — Shared Component Inventory

All shared UI components live in `frontend/src/components/ui.tsx` (~370 lines). The application uses no external component library — everything is hand-built with Tailwind CSS utility classes routed through CSS custom properties.

---

## Component Catalogue

### 1. Button
**Props:**
| Prop | Type | Default | Description |
|------|------|---------|-------------|
| tone | `"primary"` \| `"danger"` \| `"ghost"` | `"primary"` | Visual variant |
| size | `"sm"` \| `"md"` | `"md"` | Size variant |
| disabled | boolean | false | Disabled state |
| children | ReactNode | — | Button content |
| ...rest | ButtonHTMLAttributes | — | Native button props |

**CSS Classes:** `.btn`, `.btn-primary`, `.btn-danger`, `.btn-ghost`, `.btn-sm`
**Dimensions:** Height 36px (md), 28px (sm), border-radius `var(--radius)` (8px)
**States:** hover (brightness), active (scale 0.97), disabled (opacity 0.5, cursor not-allowed)

### 2. Input
**Props:** Standard `InputHTMLAttributes<HTMLInputElement>`
**CSS Class:** `.field-base`
**Dimensions:** Height 36px, padding 0 12px, border 1px `var(--line)`, radius `var(--radius)`
**States:** focus (brand ring 2px), hover (border `var(--line-2)`), disabled (opacity 0.5)

### 3. Select
**Props:** Standard `SelectHTMLAttributes<HTMLSelectElement>`
**CSS Class:** `.field-base`
**Same dimensions and states as Input

### 4. Textarea
**Props:** Standard `TextareaHTMLAttributes<HTMLTextAreaElement>`
**CSS Class:** `.field-base`
**Min-height:** 80px, resizable vertically

### 5. Field
**Purpose:** Label + input wrapper with consistent spacing
**Props:**
| Prop | Type | Description |
|------|------|-------------|
| label | string | Label text |
| children | ReactNode | Input element |

**Layout:** `flex flex-col gap-1`, label styled as `text-sm font-medium text-[var(--ink)]`

### 6. Card
**Props:**
| Prop | Type | Default | Description |
|------|------|---------|-------------|
| className | string | "" | Additional classes |
| children | ReactNode | — | Card content |
| onClick | function | — | Click handler (adds hover effect) |

**CSS Class:** `.card`
**Style:** Background `var(--surface)`, border 1px `var(--line)`, radius `var(--radius)`, padding 16px
**Interactive:** When onClick present: cursor pointer, hover shadow

### 7. Stat
**Purpose:** KPI stat card with label, value, and optional change indicator
**Props:**
| Prop | Type | Description |
|------|------|-------------|
| label | string | Stat label |
| value | string \| number | Main value |
| sub | string | Optional subtitle/change indicator |
| icon | LucideIcon | Optional icon |
| tone | string | Optional color tone |

**Layout:** Card with icon (top-right), label (small muted), value (large 1.5rem/600), sub (small, colored for positive/negative)

### 8. Badge
**Props:**
| Prop | Type | Default | Description |
|------|------|---------|-------------|
| tone | string | `"default"` | Color variant |
| children | ReactNode | — | Badge text |

**Tones:** `success` (green), `warning` (amber), `danger` (red), `info` (blue), `default` (gray), `brand` (teal)
**Auto-mapping:** Status strings automatically map to tones:
- `resolved`, `completed`, `approved`, `published`, `active`, `connected` → success
- `open`, `pending`, `draft`, `under_review`, `scheduled` → info
- `needs_human`, `awaiting_human`, `in_progress`, `warning` → warning
- `escalated`, `failed`, `cancelled`, `closed`, `lost`, `error`, `urgent` → danger

**Style:** Inline-flex, 22px height, 10px horizontal padding, 11px font, 500 weight, rounded-full
**Dark mode:** Distinct background/text color pairs for each tone

### 9. Notice
**Props:**
| Prop | Type | Description |
|------|------|-------------|
| tone | `"info"` \| `"warning"` \| `"danger"` \| `"success"` | Color variant |
| children | ReactNode | Notice content |

**Style:** Full-width banner with colored left border (3px), tinted background, padding 12px 16px

### 10. ErrorText
**Props:** `{ message: string }`
**Style:** Small red text for form validation errors

### 11. QueryState
**Purpose:** Loading/error wrapper for TanStack Query results
**Props:**
| Prop | Type | Description |
|------|------|-------------|
| query | UseQueryResult | TanStack Query result object |
| children | ReactNode | Content to show on success |

**Behavior:** Shows spinner while loading, error notice on failure, children on success

### 12. Table
**Purpose:** Full-featured data table with sort, filter, and pagination
**Props:**
| Prop | Type | Description |
|------|------|-------------|
| columns | Column[] | Column definitions |
| rows | any[] | Data rows |
| onRowClick | function | Optional row click handler |
| pageSize | number | Rows per page (default 25) |

**Column Definition:**
```typescript
{
  key: string;          // data field key
  label: string;        // header text
  render?: (val, row) => ReactNode;  // custom cell renderer
  sortable?: boolean;   // enable sorting
  width?: string;       // column width
}
```

**Features:**
- Click-to-sort headers with up/down arrow indicators
- Pagination: Previous/Next buttons, "Page X of Y" indicator, 25 rows per page
- Empty state: "No data" message
- Sticky headers using `position: sticky; top: 0; z-index: 10; background: var(--surface-2)`

**Header style:** `--surface-2` background (tinted), `0.04em` letter-spacing, uppercase, 11px font, 600 weight

### 13. Tabs
**Purpose:** Tab navigation component
**Props:**
| Prop | Type | Description |
|------|------|-------------|
| tabs | string[] | Tab labels |
| active | number | Active tab index |
| onChange | (index) => void | Tab change handler |

**Style:** `.tab-row` container, individual tabs with bottom border indicator, `--brand` color when active, margin-bottom 20px

### 14. ConfirmButton
**Purpose:** Button that requires double-click confirmation for destructive actions
**Props:**
| Prop | Type | Description |
|------|------|-------------|
| onConfirm | function | Action to execute on confirmation |
| confirmText | string | Text shown in confirm state |
| children | ReactNode | Initial button content |
| tone | string | Button tone |

**Behavior:** First click changes button text to confirmText (danger tone), second click executes action, clicking elsewhere resets

---

## Component Composition Patterns

### Page Layout Pattern
```
<div className="page-hdr">
  <h1>Page Title</h1>
  <div className="flex gap-2">
    {/* Action buttons */}
  </div>
</div>
<Tabs tabs={[...]} active={tab} onChange={setTab} />
{tab === 0 && <ComponentA />}
{tab === 1 && <ComponentB />}
```

### Form Pattern
```
<Card>
  <Field label="Name">
    <Input value={name} onChange={...} />
  </Field>
  <Field label="Description">
    <Textarea value={desc} onChange={...} />
  </Field>
  <div className="flex gap-2 mt-4">
    <Button>Save</Button>
    <Button tone="ghost" onClick={cancel}>Cancel</Button>
  </div>
</Card>
```

### List + Detail Pattern (Split Pane)
```
<div className="flex h-full">
  <div className="w-80 border-r overflow-y-auto">
    {/* List panel */}
  </div>
  <div className="flex-1 overflow-y-auto p-4">
    {/* Detail panel */}
  </div>
</div>
```

### Stat Cards Row
```
<div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
  <Stat label="Total" value={data.total} />
  <Stat label="Active" value={data.active} tone="success" />
  ...
</div>
```

---

## Third-Party UI Dependencies

| Library | Usage | Import Pattern |
|---------|-------|---------------|
| Recharts | Charts only (AreaChart, PieChart, BarChart, Cell, LabelList, ResponsiveContainer, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Area, Pie, Bar) | Per-component import from `recharts` |
| Lucide React | Icons only | Named imports: `import { Icon } from "lucide-react"` |
| TanStack Query | Data fetching state | `useQuery`, `useMutation`, `useQueryClient` |

No component library (no shadcn, no MUI, no Ant Design, no Tremor). All components are custom-built.
