# Staff routes

Any listed permission grants navigation. All staff routes require login.

|Path|Page|Permission|Component|
|---|---|---|---|
|/|Executive Dashboard|"dashboard.view"|Dashboard|
|/inbox|Unified Inbox|"conversations.view"|Inbox|
|/calls|Live Calls|"conversations.view"|Calls|
|/contacts|Contact Directory|"contacts.view"|Contacts|
|/tickets|Tickets and Complaints|"tickets.view"|Tickets|
|/ai/agents|AI Agents|"ai.view"|Agents|
|/ai/playground|AI Playground|"ai.playground"|Playground|
|/ai/providers|Cloud Providers|"ai.view"|Providers|
|/ai/governance|AI Governance|"governance.manage", "ai.view"|Governance|
|/knowledge|Knowledge Base|"knowledge.view"|Knowledge|
|/appointments|Appointments|"appointments.view"|Appointments|
|/services|Services and Pricing|"services.view"|Services|
|/webchat|Website Chat|"settings.manage"|WebChat|
|/automation|Automated Workflows|"settings.manage"|Automation|
|/reports|Contact Centre Reports|"dashboard.view"|Reports|
|/costs|Cost Management|"costs.view"|Costs|
|/users|Users|"users.manage"|Users|
|/audit|Audit Logs|"audit.view"|AuditLogs|
|/health|System Health|"health.view"|Health|
|/backups|Backups|"settings.manage"|Backups|
|/settings|System Settings|"settings.manage"|SettingsPage|
|/account|My Account|Authenticated|Account|

Public test host /widget-demo.html embeds widget.js.

## API inventory by router (relative to /api/v1 except webhooks and sockets)

### admin
- @router.get("/analytics/dashboard")
- @router.get("/costs/assumptions")
- @router.post("/costs/simulate")
- @router.get("/costs/summary")
- @router.put("/costs/budget")
- @router.get("/settings")
- @router.put("/settings/{key}")
- @router.get("/audit")
- @router.get("/health/live", include_in_schema=False)
- @router.get("/health/ready", include_in_schema=False)
- @router.get("/health/status")

### ai
- @router.get("/ai/agents")
- @router.patch("/ai/agents/{agent_id}")
- @router.get("/ai/agents/{agent_id}/versions")
- @router.get("/ai/providers")
- @router.post("/ai/providers")
- @router.patch("/ai/providers/{provider_id}")
- @router.post("/ai/providers/{provider_id}/test")
- @router.post("/ai/providers/{provider_id}/default")
- @router.post("/ai/playground")
- @router.get("/ai/governance")
- @router.post("/ai/governance/kill-switch")
- @router.get("/ai/usage")

### auth_users
- @router.post("/auth/login")
- @router.get("/auth/me")
- @router.post("/auth/mfa/setup")
- @router.post("/auth/mfa/enable")
- @router.post("/auth/mfa/disable")
- @router.put("/auth/me/availability")
- @router.get("/roles")
- @router.post("/roles")
- @router.get("/users")
- @router.post("/users")
- @router.patch("/users/{user_id}")

### conversations
- @router.get("/conversations")
- @router.get("/conversations/{conv_id}")
- @router.post("/conversations/{conv_id}/takeover")
- @router.post("/conversations/{conv_id}/release")
- @router.post("/conversations/{conv_id}/resolve")
- @router.post("/conversations/{conv_id}/read")
- @router.post("/conversations/{conv_id}/messages")
- @router.get("/escalations")
- @router.get("/contacts")
- @router.post("/simulator/inbound")
- @router.get("/simulator/outbox")
- @webhook_router.get("/webhooks/whatsapp")
- @webhook_router.post("/webhooks/whatsapp")
- @webhook_router.websocket("/ws")

### extras
- @router.get("/automation")
- @router.put("/automation/settings")
- @router.post("/automation/run")
- @router.get("/reports/operational")
- @router.get("/feedback")
- @router.get("/backups")
- @router.post("/backups/run")
- @router.post("/backups/{backup_id}/verify")
- @router.post("/calls/simulate/start")
- @router.post("/calls/{call_id}/say")
- @router.post("/calls/{call_id}/hangup")
- @router.get("/calls")
- @public_router.post("/public/webchat/session")
- @public_router.post("/public/webchat/message")
- @public_router.post("/public/webchat/messages")
- @public_router.get("/public/webchat/messages", deprecated=True)

### knowledge
- @router.get("/knowledge/categories")
- @router.get("/knowledge/documents")
- @router.post("/knowledge/documents")
- @router.post("/knowledge/upload")
- @router.get("/knowledge/documents/{doc_id}")
- @router.patch("/knowledge/documents/{doc_id}")
- @router.post("/knowledge/documents/{doc_id}/status")
- @router.post("/knowledge/search")

### operations
- @router.get("/departments")
- @router.get("/services")
- @router.post("/services")
- @router.post("/services/{service_id}/prices")
- @router.post("/prices/{price_id}/approve")
- @router.post("/prices/{price_id}/retire")
- @router.get("/appointments/slots")
- @router.post("/appointments/slots")
- @router.get("/appointments")
- @router.post("/appointments")
- @router.post("/appointments/{ref}/reschedule")
- @router.post("/appointments/{ref}/cancel")
- @router.get("/tickets")
- @router.post("/tickets")
- @router.patch("/tickets/{ticket_id}")
