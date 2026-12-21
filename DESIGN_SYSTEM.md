# MICEI interface guide

Use Tailwind utility scales from frontend/tailwind.config.js and the semantic custom properties in frontend/src/index.css. Preserve the navy shell and teal selection. The eye symbol is a proposed interface mark pending institutional review.

|Use|Convention|
|---|---|
|Backgrounds|Canvas #F4F7FA, surface #FFFFFF, rail #102B46, border #DBE3EC|
|Content|Ink #142C46, secondary #53657A, blue action #1D56C4, teal #08766E|
|Status|Pair visible text with green success, amber caution, red failure or blue information. Use Badge for labels and Notice for messages.|
|Dark mode|Apply the dark class to the root. Use the surface, ink, hover, line and muted variables for custom controls.|
|Type|Inter when installed, then system sans. Root 16px. Page title 20px, operational copy 14px, supporting text 12px. Use medium or semibold headings and tabular numbers.|
|Spacing|Use 4px increments. Standard card padding 16px, compact padding 12px. Main gutter 24px on desktop.|
|Geometry|Panel radius 10px. Controls 6px. Use the panel shadow for surfaces and the stronger dialog shadow only for overlays.|
|Interaction|Icons 16–20px. Buttons 38px or compact 32px, compact mobile 40px. Focus outline 3px with offset. Transitions 160ms. Respect reduced motion.|
|Layering|Scrollable grids contain sticky headers at layer 1. The skip link sits above the shell. Native modal dialogs use the browser top layer.|
|Breakpoints|Mobile first, tablet at 768px, desktop rail at 1024px, expanded inbox detail at 1280px.|

Use PageHeader for screen purpose and actions, Card for sections, Stat for comparable metrics, QueryState for reads and ErrorText for mutations. Disable pending actions. Keep confirmation text specific to the record. Use Field around the primary control, native input constraints and visible hints. Keep a text equivalent beside charts.

Table operates on loaded rows. Use server filters first for large datasets. The generic comparison uses displayed text with numeric collation. Supply domain-specific ordering for dates and monetary values when chronological or arithmetic ordering matters.
