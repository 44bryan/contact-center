# Frontend changes · 16 December 2026

|Area|Implemented|Source under frontend/src unless specified|
|---|---|---|
|Shell|Sign-in, password visibility, bilingual navigation, role-filtered page search with Ctrl+K, profile, availability, status panel, mobile drawer, lazy page imports, route recovery|App.tsx, index.css|
|Shared controls|Responsive actions, sticky headers, filtering, display-value sorting, pagination, native confirmations, retry and skeleton states|components/ui.tsx|
|Session|Stale 401 protection, expiry notice, request cancellation option, WebSocket subprotocol and retry backoff|lib/api.ts, lib/app.tsx|
|Inbox and channels|Thread-specific drafts, note separation, compact mobile navigation, contact details, ownership feedback, simulated call controls, widget polling by POST|pages/Inbox.tsx, pages/Extras.tsx, frontend/public/widget.js|
|Reporting|Permission-based shortcuts, date series, scoped metrics, chart data alternative, report pagination, protected cost writes, atomic budget updates|pages/Analytics.tsx, pages/Extras.tsx|
|Operations|Same-department reschedule, booking receipt, cancellation feedback, Cameroon dates, ticket edit protection and shared pricing grids|pages/Operations.tsx|
|Administration|Audit search debounce, pending role controls, settings feedback, reminder confirmation and validation, MFA code input, shared backup dialogs|pages/Admin.tsx, pages/Extras.tsx|
|AI and knowledge|Playground failure recovery and session isolation during requests, AI labels, file checks and source review guidance|pages/AI.tsx, pages/Knowledge.tsx|
|Server|Role checks, synthetic isolation, ownership, event filtering, reporting, budget transaction and appointment capacity updates|backend/app/api/routes/{admin,conversations,extras}.py, backend/app/services/{common,conversation,hospital}.py|
|Verification|Integration regressions, browser harnesses, baseline and updated captures|backend/tests/test_api.py, qa/, frontend/package-lock.json|

[Visual comparison](qa/sheet.png) · [Route matrix](FRONTEND_ROUTE_MATRIX.md) · [Component inventory](COMPONENT_INVENTORY.md) · [Limitations](KNOWN_ISSUES.md)
