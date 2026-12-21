# ADR 0001 — Modular monolith with a deterministic orchestration core

Status: accepted (2026-11-27)

## Context
The hospital needs a contact centre it owns and can run cheaply, that must never invent prices,
bookings or clinical advice, and that should work before any cloud contract is signed.

## Decision
1. **One deployable application** (FastAPI + PostgreSQL + React) with module boundaries
   (`ai`, `rag`, `channels`, `services`, `api`) instead of microservices.
2. **The orchestrator is deterministic code, not an autonomous agent loop.** Safety screening,
   intent routing and every multi-step action (book, cancel, verify, complain) are explicit state
   machines that call typed tools. The language model is used only to phrase answers from approved
   sources, and its output is validated.
3. **The core is framework-free** (no web or database imports) so it is unit-testable anywhere and
   reusable by every channel, including future voice.
4. **Providers are adapters behind one interface**; the default is a mock so demos and tests cost nothing.
5. **No automatic provider fallback**: moving patient text to another processor is an explicit, audited decision.

## Consequences
+ Predictable, auditable behaviour; critical paths covered by fast tests; no model needed for bookings or prices.
+ Small operational footprint; easy for a small IT team to run.
− Less conversational flexibility than a tool-calling agent; unusual phrasings fall back to
  clarification or a human. Mitigation: add an LLM intent classifier behind the same safety gates.
− Rule lists (intents, emergencies, injection) need maintenance and clinical review.
− A single process handles webhooks and AI calls; add a worker queue before high volume.
