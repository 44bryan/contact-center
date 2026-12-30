# Remediation plan, in order

## P0
1. Clinician review of AI safety wording and the surgery preparation draft (docs/CLINICIAN_REVIEW_PROPOSAL.csv). Acceptance: signed approval; multi-intent test (painful eyes + location + price) reviewed on the real model.

## P1
2. Render configuration: remove PILOT_MODE, set GROQ_API_KEY, AI replies on. Acceptance: Playground answers from published documents.
3. Live WhatsApp test with test phones: receive, reply, template send, delivery status. Approve surgery_update_notice and optical_ready_notice in Meta.
4. Knowledge Base content: import website drafts, review, publish; add prices for other services.
5. Backup restore: implement and rehearse restore into an isolated database. Acceptance: row counts match.
6. Data-protection review and approval before any real patient data.
7. Telephony layer (needs PBX access): SIP/IVR, STT/TTS provider, recording consent.
8. EHR connector (needs API specs).
9. External security review / penetration test.

## P2
10. Authenticated patient portal. 11. Neural embeddings and reranker, OCR for scans. 12. External alerting for health. 13. Reconcile AI and WhatsApp costs with real invoices.

## P3
14. Trained sentiment model. 15. Real screen-reader pass (NVDA).
