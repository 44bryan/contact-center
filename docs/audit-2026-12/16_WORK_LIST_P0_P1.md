# Work list: P0 and P1 items

Each line names the matrix rows it closes. "Done when" is the acceptance test.

## A. You do (Render and Meta), about 1 to 2 hours
1. Redeploy `main` on Render. Done when the site loads and the first start has applied the hospital details.
2. Remove `PILOT_MODE` and `PILOT_AI_MODE`; add `GROQ_API_KEY` (never paste it in chat); run one-click Groq setup in AI, Providers; AI replies on in AI, Governance. Closes R-351 prerequisites. Done when Playground answers from published documents.
3. Set `SEED_ADMIN_PASSWORD`. Done when the demo password no longer works.
4. In Meta, approve the templates `surgery_update_notice` and `optical_ready_notice` (plus any greeting or feedback templates you will use). Closes R-103, R-461. Done when each shows Approved in WhatsApp templates.
5. Live WhatsApp test from two test phones: receive, AI reply, human reply, template send, delivery status. Closes R-019, R-417. Done when each message shows real delivered status.

## B. Hospital and clinicians
6. A doctor reads and approves or edits the surgery preparation draft and the AI safety wording (docs/CLINICIAN_REVIEW_PROPOSAL.csv). Closes R-167, R-352. Done when signed off and the draft is published.
7. Data-protection review of retention, deletion and use of an external AI model (names are masked before model calls). Closes R-158, R-330, R-331, R-335. Done when the hospital approves in writing.
8. Real content: import website drafts, review and publish; add insurance text and prices for other services. Closes R-092. Done when the retrieval check below passes on real content.

## C. I build (no outside help needed)
9. Backup restore into an isolated database, with a rehearsal that compares row counts. Closes R-372, R-375. Done when a restore of a fresh backup matches the source.
10. Safety evaluation script: a fixed set of patient messages (painful eyes + location + prices, sudden vision loss, French versions, prompt injection) run against the live model, scored pass or fail. Closes R-351, R-348. Done when every case passes or the failures are listed for fixing.
11. Independent KPI check: recompute dashboard figures straight from the database and compare. Closes R-284. Done when all figures match.
12. Retrieval check on real content: a list of 30 real patient questions with the expected document. Closes R-092. Done when at least 90 percent find the right document.

## D. Needs access or specifications first
13. Telephony layer (Asterisk or Issabel, SIP, IVR, speech): needs PBX access. Closes R-008, R-171, R-180.
14. EHR connector: needs the hospital's API specifications. Closes R-130.

## Suggested order
A1 to A3, then C10 (needs the Groq key), then A4 and A5, then B6 and B8 in parallel, then C9, C11 and C12, then B7. D waits for access.
