# Browser tests

These scripts drive the real application in a browser. **They create, change and delete records, so run them only on a test copy of the database.**

1. Start a backend with a copied database, and the frontend pointed at it.
2. Set `E2E_URL` (for example `http://127.0.0.1:5173`), `E2E_ADMIN_EMAIL`, `E2E_ADMIN_PASSWORD`, and `E2E_TEST_PASSWORD` (a password for the test accounts the script creates).
3. Run `node e2e/login.mjs` once.

| Command | What it checks |
|---|---|
| `node e2e/sweep.mjs` | Every page at five sizes, light and dark, English and French: errors, overflow, small targets, accessibility rules (axe) and untranslated text |
| `node e2e/roles.mjs agent,auditor` | Every page as each role: no refused requests in the menu, nothing loaded on closed pages |
| `node e2e/flows.mjs all` | Forms and actions on every page, and each repaired defect |
| `node e2e/live.mjs` | Messages between two people, live updates, sign-in, two-step sign-in, offline and server errors |

Set `E2E_BROWSER=firefox` or `webkit` to use another engine. Install it first with `npx playwright-core install firefox webkit`.

The `referrals`, `campaigns`, `newsletters`, `outreach` and `qa` flows need the backend repair described in `docs/redesign/BACKEND_CHANGES_FOR_APPROVAL.md`, or data that already exists.
