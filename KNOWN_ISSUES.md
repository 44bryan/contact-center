# Release blockers and remaining work

## P0 · Before any patient data or external traffic

- Local demo uses synthetic data, SQLite, demo access and simulated providers. Live EHR, PBX, speech, Meta, SMS, email and AI integrations require approved endpoints, test accounts, credentials and end-to-end acceptance. Provide credentials through protected deployment configuration.
- Clinical escalation rules, bilingual content, pricing, data processing, retention and privacy require institutional review. No clinical approval, compliance certification or production authorization is recorded.
- The bearer token remains in sessionStorage. The current staff client uses a WebSocket subprotocol and the widget polls by POST. Legacy URL-based clients remain supported for compatibility. Migrate those clients and redact sensitive query parameters and authorization headers across all logs. Review session revocation, identity integration, department isolation and document scanning before release.
- Production infrastructure, monitoring, off-site backup, restoration drills, load tests and failover remain unverified. No production deployment or migration was performed.

## P1 · Workflow coverage

- Staff transfer, media, saved replies, authenticated patient portal, real call queues and hospital record synchronization remain open. The inbox displays the most recent 500 messages. Drafts survive thread changes only while Inbox stays mounted. Protect unsaved changes across route exits in a future pass.
- Page search covers authorized navigation. The status dialog shows current system notices, without a persistent notifications history. Translation coverage includes shell and shared actions, with English remaining in workflow copy.
- Staff rescheduling uses the local store. Verify specialist eligibility, notification policy and past-slot constraints at the hospital integration boundary. Synthetic tests do not establish capacity guarantees under production load.

## P2 · Additional verification

- Generic grid filtering and sorting apply to loaded records. Some API pages cap the result set. Add server pagination and typed sorting across modules.
- Complete browser, dark theme, keyboard, screen-reader, zoom, role matrix and adverse-network testing. See ACCESSIBILITY_REPORT.md and UI_UX_TEST_REPORT.md. Resolve the TestClient dependency deprecation before the next framework upgrade.
- Review the proposed eye mark with MICEI. Validate performance on hospital devices with production assets and representative networks.
