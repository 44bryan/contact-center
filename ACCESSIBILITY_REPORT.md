# Accessibility review · 16 December 2026

Testing targeted WCAG A and AA rules tagged wcag2a, wcag2aa, wcag21a, wcag21aa and wcag22aa in axe-core. The login screen passed 18 applicable automated rules at 1440 and 19 at 390 with no violations reported. The final sweep tested login and 22 authenticated routes at both 1440 and 390 pixels. No tagged violations were emitted in that sweep. In 34 of the 46 scans, axe marked some color contrast checks incomplete. These need manual inspection. See [results](qa/final/results.json), [browser harness](qa/final.cjs) and [login checks](qa/measure.cjs).

Keyboard automation verified Enter submission, Ctrl+K search, Enter to select a route and Ctrl+Enter to send a reply. Desktop and mobile screenshots show distinct navigation and labeled controls. The sweep does not certify WCAG conformance. Review screen-reader output for data tables and charts, focus return in dialogs, dark mode contrast, 200% zoom, live announcements and keyboard-only completion of all workflows with representative staff.

