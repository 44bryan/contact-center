# Frontend audit
The Vite SPA mounts React Router under a React Query client. FastAPI checks permissions per request. Login supports TOTP. A tab-scoped bearer token restores sessions. Recharts, Lucide and Tailwind are shared across the product. See FRONTEND_ROUTE_MATRIX.md for routes and endpoints, COMPONENT_INVENTORY.md for modules and before-ui.zip for the checkpoint.

|Priority|Finding|Impact|
|---|---|---|
|P0|Thread ownership transitions lack atomic checks. Cost writes use view access.|Conflicting agent actions and unauthorized assumptions|
|P0|WebSocket URL includes bearer token|Access logs can contain credentials|
|P1|Lucide size type mismatch, eager imports, fixed sidebar, no route recovery|Build failure and inaccessible mobile actions|
|P1|Draft state and oldest-first message cap, unclear report filter scope|Wrong recipient risk and misleading data|
|P2|14px root, unbounded tables, non-modal confirmation overlay, low contrast|Reading, keyboard and scanning difficulty|
|P3|Login hierarchy, nav density, inconsistent status presentation|Orientation and visual polish|

Local mode uses synthetic records. Provider accounts, PBX, EHR and clinical approvals are outside the frontend. Browser tests and automated checks are scoped separately.
