# 16 — Visual QA Findings

This document catalogues visual quality issues, inconsistencies, and areas for improvement discovered during the extraction audit. These are observations for the redesign team — no changes have been made.

---

## Critical Issues

### 1. Incomplete Dark Mode Coverage
- **Location:** Badge component, various inline styles
- **Issue:** Some Tailwind utility classes bypass the token system and use hardcoded slate colors. The CSS override layer handles `text-slate-*`, `bg-slate-*`, and `border-slate-*`, but any inline `style=` attributes or non-slate Tailwind colors (e.g., `blue-600`, `green-500`) don't adapt to dark mode.
- **Impact:** Some elements may have poor contrast or invisible text in dark mode
- **Recommendation:** All color references should use CSS custom properties

### 2. Mobile Navigation Drawer Direction
- **Location:** `index.css` `.slide-in` keyframe
- **Issue:** The mobile nav drawer is positioned at `right:0` but originally animated from `-100%` (left). Fixed to `translateX(100%)` during CSS audit, but the overall mobile navigation UX needs redesign consideration.
- **Impact:** Mobile users may find the drawer interaction inconsistent with expectations
- **Recommendation:** Reconsider drawer placement (left-side is conventional for navigation)

### 3. Chart Readability on Dark Background
- **Location:** All Recharts charts in Analytics.tsx
- **Issue:** Charts use fixed hex colors (`PALETTE`, `CH_COLOR`, `STS_COLOR`) that don't adapt to dark mode. While the colors are bright enough for dark backgrounds, the chart grid lines, axis labels, and tooltips use Recharts defaults that may not respect the dark theme.
- **Impact:** Chart grid lines and text may be invisible or low-contrast in dark mode
- **Recommendation:** Pass theme-aware tick/grid colors to Recharts components

---

## Moderate Issues

### 4. Inconsistent Spacing Between Sections
- **Location:** Various pages
- **Issue:** Some pages use `mb-6` (24px) between sections, others use `mb-4` (16px) or `gap-4`. The design token system defines `page-hdr` margin as 20px and tab margin as 20px, but interior spacing varies.
- **Recommendation:** Standardize section spacing to a single token (e.g., `--space-section: 24px`)

### 5. Table Header Text Style
- **Location:** `ui.tsx` Table component
- **Issue:** Table headers use the Stripe-inspired pattern (`surface-2` bg, uppercase, `0.04em` tracking, 11px, 600 weight, `--muted` color). This is consistent but the sticky header background in dark mode uses `--surface-2` which may blend with the main surface on some screens.
- **Recommendation:** Ensure sufficient contrast between `--surface-2` and `--surface` in dark mode

### 6. Badge Text Truncation
- **Location:** Badge component
- **Issue:** Long status strings are not truncated. If a status value is unexpectedly long (e.g., from a custom workflow state), the badge could overflow its container.
- **Recommendation:** Add `max-width` and `text-overflow: ellipsis` to badge styling

### 7. Form Field Label Alignment
- **Location:** Field component, various forms
- **Issue:** Labels use `text-sm font-medium` but some pages override this with inline styles. The `Field` component in `ui.tsx` is not always used — some forms use raw `<label>` elements with varying styles.
- **Recommendation:** Enforce `Field` component usage across all forms

### 8. Empty State Inconsistency
- **Location:** Multiple tables and lists
- **Issue:** Some tables show "No data" text, others show nothing, others show a full empty-state illustration. The table component has a built-in empty state but it's plain text.
- **Recommendation:** Create a standard `EmptyState` component with icon, title, and optional action

---

## Minor Issues

### 9. Scroll Behavior on Split Pane Views
- **Location:** Inbox (3-panel), Tickets (list+detail), Contacts (list+detail)
- **Issue:** Independent scroll areas work correctly, but there's no visible scroll indicator. Users may not realize content extends below the fold.
- **Recommendation:** Add subtle scroll shadow indicators at top/bottom of scrollable areas

### 10. Focus Indicator Visibility
- **Location:** All interactive elements
- **Issue:** Focus rings use `--brand` color (2px ring) which is subtle. Keyboard-only users may have difficulty tracking focus.
- **Recommendation:** Increase focus ring visibility, consider offset focus ring

### 11. Loading State Flash
- **Location:** All pages using TanStack Query
- **Issue:** The `QueryState` component shows a spinner during data fetch. On fast connections, this causes a brief flash before content appears.
- **Recommendation:** Add a minimum display time or use skeleton loading states

### 12. Touch Target Sizes
- **Location:** Small buttons, tag X buttons, table actions
- **Issue:** Some interactive elements (tag remove buttons, small icon buttons) may be below the recommended 44x44px touch target for mobile.
- **Recommendation:** Ensure all interactive elements meet WCAG 2.5.5 (44x44px minimum)

### 13. Sidebar Section Collapse State
- **Location:** App.tsx sidebar
- **Issue:** Section collapse state is not persisted. Refreshing the page resets all sections to expanded.
- **Recommendation:** Persist collapse state in localStorage

### 14. Breadcrumb Truncation
- **Location:** Topbar breadcrumb
- **Issue:** Long page names could overflow the breadcrumb area on narrow screens.
- **Recommendation:** Add truncation with tooltip for full name

---

## Accessibility Gaps

### A1. Missing ARIA Labels
- Icon-only buttons lack `aria-label` attributes
- Status badges lack `role="status"` or `aria-live` for screen readers
- Chart sections lack descriptive `aria-label` or `role="img"` with alt text

### A2. Color-Only Information
- Status is conveyed solely through badge colors — no text pattern or icon for color-blind users
- Chart segments rely on color differentiation only (no patterns or textures)

### A3. Keyboard Navigation
- Modal dialogs (search, confirmations) may not trap focus properly
- Tab order in split-pane layouts may skip panels unexpectedly
- Dropdown menus may not support arrow-key navigation consistently

### A4. Screen Reader Support
- Dynamic content updates (new messages, notifications) may not be announced
- Chart data is not accessible to screen readers
- Form error messages may not be associated with their fields via `aria-describedby`

---

## Performance Observations

### P1. Bundle Size
- All pages are lazy-loaded via `React.lazy()` — good for initial load
- Recharts is imported in Analytics.tsx — adds ~100KB to that chunk
- Lucide icons are individually imported — tree-shaken correctly

### P2. API Call Patterns
- Dashboard makes 2 parallel API calls (dashboard + comparison) on mount — efficient
- Inbox polls for new messages via WebSocket — no unnecessary polling
- Some pages make API calls on tab switch even when data hasn't changed — could benefit from cache headers

### P3. Re-render Patterns
- TanStack Query handles caching well (default stale time)
- Large list re-renders (conversation list with 50+ items) could benefit from virtualization
- Chart re-renders on window resize could be debounced

---

## Summary for Redesign

| Priority | Count | Description |
|----------|-------|-------------|
| Critical | 3 | Dark mode gaps, mobile nav, chart theming |
| Moderate | 5 | Spacing, headers, badges, forms, empty states |
| Minor | 6 | Scroll, focus, loading, touch targets, persist, truncation |
| Accessibility | 4 | ARIA, color-only info, keyboard, screen reader |
| Performance | 3 | Bundle, API patterns, re-renders |
| **Total** | **21** | |
