# Browser QA · 16 December 2026

## Verified in local Chrome
The [baseline](qa/before/results.json) covers 22 authenticated routes from the checkpoint at 1440 × 900. The [updated run](qa/final/results.json) covers the same routes at 1920, 1440, 1280, 1024, 768 and 390 pixels, each 900 pixels tall. All 132 combinations retained the requested pathname and nonempty main region without document-level horizontal overflow. The updated pass recorded no uncaught page errors or HTTP failures. It used the demo administrator and browser history navigation. Internal table scrolling, clipping and every control were not automatically validated.

[Compare sample screens](qa/sheet.png) or review [originals](qa/before/) and [updated captures](qa/final/). The mobile inbox gives the list its own view. Tables such as Users need horizontal scrolling. The synthetic dashboard sample contains only a single day of activity.

## Workflows
The isolated Chrome run used a fresh SQLite database with synthetic records. Sign-in, Ctrl+K search, keyboard navigation to Inbox, simulated WhatsApp receipt, opening the thread, takeover, Ctrl+Enter reply, resolution and the survey response rendered successfully. Search to Appointments, selecting a time slot, booking a synthetic patient, moving that appointment and verifying the success message passed. Only HTTP API traffic was forwarded to the disposable instance. This does not establish real-time event delivery or external channel readiness.

Initial hot reload runs showed translation reference errors and transient backend failures. These did not recur on the stable pass with hot reload suppressed. Edge testing was inconclusive. Other roles, direct deep links, multi-user browser contention, failed deliveries, transfers, full localization, production connections and comprehensive visual regression remain unverified in the browser.

## Repeat locally
Use a demo-only system and synthetic data. From qa install packages with npm ci and use node final.cjs review with the app at port 5173. Inspect review/results.json and screenshots. The comparison sheet is from the earlier stable pass. Run node workflow.cjs from qa with port 8177 free and the Windows backend virtual environment installed. Baseline comparisons require the checkpoint Vite server on port 5174 and the same demo API.

