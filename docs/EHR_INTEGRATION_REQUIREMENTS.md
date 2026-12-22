# EHR integration: requirements for the supplier

Written 22 December 2026. **Status: Blocked by external dependency** (supplier documentation) and **Awaiting hospital
approval** (governance). No real EHR endpoint is known, and none is invented here. This document states what the MICEI
contact centre needs, so the EHR supplier can say what it can offer and how.

Audience: the EHR supplier's technical contact, the hospital's IT lead, and the data protection lead. Send section 2
onward. Section 1 is for internal use.

## 1. What exists in the application today (internal)

- The application keeps its **own database** (contacts, conversations, appointment slots and bookings, tickets). That
  database stays separate from the EHR. The contact centre never writes into EHR tables and the EHR never reads the
  contact centre's database.
- The AI assistant and staff screens reach appointment and patient data only through a fixed list of named operations
  (`HospitalBackend`, `backend/app/ai/tools.py`), never free queries: `get_departments`, `get_hospital_services`,
  `get_consultation_price`, `get_available_appointments`, `get_appointment`, `get_patient_appointments`,
  `book_appointment`, `cancel_appointment`, `reschedule_appointment`, `create_complaint`.
- `EHR_CONNECTOR` selects the implementation (`backend/app/services/ehr.py`):
  - `local` (default): the contact centre's own tables.
  - `mock_ehr`: the same local data behind a stand-in that can be switched to "down", used to test failure behaviour. It
    is **not** a records system and the application refuses to start in production with it.
  - Any other value is rejected. **No real connector exists.**
- A real connector would implement the same operations and be wrapped in `Guarded`: reads are retried (3 attempts),
  writes are never retried (a retry could book twice), and after 3 consecutive failures the system stops calling for 30
  seconds (circuit breaker), after which the assistant says it cannot reach records and hands over to a person. This is
  tested with stand-ins only (`tests/test_ehr.py`).
- The Integrations screen shows the EHR as "not built".
- Booking has an idempotency key per request. Appointment statuses are `booked`, `cancelled`, `completed`, `no_show`.
  There is **no "confirmed by patient" status** yet; confirmation would need one.
- Not covered by the existing interface, so new for any supplier work: identity matching against EHR patients, patient
  confirmation, follow-up information, optical order notifications.

## 2. Purpose and principles

The contact centre answers patients on WhatsApp, email, web chat and (later) phone, and books and reminds appointments.
It needs a **minimum** of data from the EHR to do this safely.

1. **Read-only first.** Phase 1 reads only. Writes (booking, cancel, reschedule) come in a later phase after a separate
   approval, each with an idempotency key.
2. **Data minimisation.** Return only the fields listed below. No clinical notes, diagnoses, results or images unless a
   field is explicitly approved by the hospital's clinical lead.
3. **Separate databases.** The contact centre keeps its own copy of only what it needs (for example appointment
   reference and time for reminders) and states the retention period.
4. **No guessing.** If identity cannot be confirmed with certainty, the answer is "no match" and a person takes over.

## 3. Capabilities requested

| # | Capability | Needed for | Minimum fields returned | Phase |
|---|---|---|---|---|
| 1 | Identity matching | Link a WhatsApp or phone number to one patient before giving any personal information | Match yes/no, an opaque patient id, first name; confidence or reason when ambiguous. Search by phone number, and by name plus date of birth. Never return a list of candidates to the caller | 1 |
| 2 | Availability | Offer free slots by department or doctor | Slot id, start, end, department, clinician display name, location | 1 |
| 3 | Upcoming appointments for a patient | Answer "when is my appointment" | Reference, start, department, clinician, status | 1 |
| 4 | Appointment confirmation | Record that the patient confirmed or declined by reply | Write: confirmation flag and time, by appointment reference | 2 |
| 5 | Reminder support | Send reminders at set times | A change feed or the ability to list appointments in a date range, with status and cancellation changes | 1 |
| 6 | Approved follow-up information | Tell a patient generic follow-up facts the hospital has approved (for example "follow-up visit due on date X") | Only fields listed by the clinical lead; no clinical content | 2 |
| 7 | Optical order notifications | Tell a patient their glasses or lenses are ready | Order reference, status (received, in production, ready for pickup), ready date, pickup location. No prescription values | 2 |
| 8 | Booking, cancel, reschedule | Let the AI or staff book | Write with idempotency key; returns reference | 3 |

## 4. Technical requirements

**Authentication and transport**
- HTTPS with a current TLS version. Machine-to-machine credentials (OAuth client credentials, API key with rotation, or
  mutual TLS). Please say which, and how credentials are rotated and revoked.
- A separate credential per environment and per capability scope (read-only credential for phase 1).
- Optional IP allow-listing of the contact centre server.

**Test environment**
- A sandbox with **synthetic patients only**, same API as production, resettable, with test data for: ambiguous names,
  unknown patient, cancelled appointment, no free slots, optical order in each status.
- A way to simulate downtime and slow responses.

**Error handling**
- Documented error codes and a distinction between "not found", "invalid request", "not allowed", "temporarily unavailable"
  and "server error".
- Timeouts: please state typical and maximum response times. The contact centre uses short timeouts and hands over to a
  person when the EHR does not answer.
- Idempotency for every write.

**Audit**
- The EHR logs each request with the credential used. The contact centre logs the operation, the opaque patient id and
  the time, not the content returned. Please state whether you can share your access log for a given day.

**Rate limits and service levels**
- Requests per minute allowed, burst size, and behaviour when exceeded.
- Availability target, maintenance windows, support contact and response times, incident notice.

**Data protection**
- Where the data is processed and stored; whether any subprocessor is involved.
- Written confirmation that the hospital authorises this access, and the legal basis.
- No patient data in URLs or logs. Pseudonymous ids in logs.
- Retention: the contact centre keeps EHR-derived data only as long as needed for the purpose, and deletes it on request
  from the hospital.
- Notification of any breach affecting this integration.

## 5. Please complete (supplier)

| # | Question | Supplier answer |
|---|---|---|
| 1 | Product name and version; is there an API (REST, HL7 v2, FHIR, SOAP, database view, file exchange)? | |
| 2 | Link to API documentation and a sample request and response for each capability above | |
| 3 | Authentication method and credential scope | |
| 4 | Base address of the sandbox and of production; are they publicly reachable or via VPN | |
| 5 | Identity matching: which identifiers can be searched (phone, national id, date of birth, name); how ambiguity is reported | |
| 6 | Availability: how free slots are modelled; can slots be held while the patient decides | |
| 7 | Appointment status values and how a patient confirmation can be recorded | |
| 8 | Change feed or webhook for new, changed and cancelled appointments; otherwise the polling limit | |
| 9 | Follow-up information: which fields exist and which can be exposed without clinical content | |
| 10 | Optical orders: is there an order status; which values; how a "ready" event is exposed | |
| 11 | Write operations available, with idempotency support | |
| 12 | Rate limits and response time guarantees | |
| 13 | Availability target, maintenance windows, support contact | |
| 14 | Audit logging available to the hospital | |
| 15 | Data hosting location and subprocessors | |
| 16 | Cost, contract terms and lead time to open a test environment | |
| 17 | Languages and character sets (French accents, Cameroonian names) | |
| 18 | Time zone handling (Africa/Douala) and date formats | |
| 19 | Known limits (maximum days ahead for availability, pagination) | |
| 20 | Contact person for technical questions | |

## 6. Hospital decisions needed (internal)

- [ ] Who authorises EHR access, and in writing
- [ ] Which fields are approved for each capability (clinical lead)
- [ ] Retention period for EHR-derived data in the contact centre
- [ ] Whether the AI may confirm an appointment on its own or only staff
- [ ] Out-of-hours behaviour when the EHR is down
- [ ] Test plan with synthetic patients and sign-off before any real patient is linked
