# 01 — Application Overview

## Product Identity
- **Name:** MICEI AI Contact Centre
- **Domain:** Healthcare contact centre for MICEI (Magrabi ICO Cameroon Eye Institute), an ophthalmology hospital in Douala, Cameroon
- **Purpose:** AI-powered omnichannel patient communication platform combining WhatsApp, voice, webchat, SMS, and email with intelligent triage, appointment booking, knowledge-base-driven answers, and human escalation
- **Currency:** XAF (Central African CFA franc), formatted with `Intl.NumberFormat("fr-CM", {style:"currency", currency:"XAF"})`
- **Timezone:** Africa/Douala (WAT, UTC+1)
- **Languages:** English (primary), French (full UI + patient-facing)

## Technology Stack

### Frontend
| Layer | Technology | Version |
|-------|-----------|---------|
| Framework | React | 18.x |
| Language | TypeScript | 5.x |
| Build tool | Vite | 5.x |
| CSS framework | Tailwind CSS | 3.x |
| State management | TanStack Query | v5 |
| Charts | Recharts | 2.13.x |
| Icons | Lucide React | latest |
| Routing | Hash-based (`window.location.hash`) | custom |

### Backend
| Layer | Technology | Version |
|-------|-----------|---------|
| Framework | FastAPI | 0.100+ |
| ORM | SQLAlchemy | 2.0 |
| Database | SQLite (dev) | 3.x |
| Migrations | Alembic | 1.x |
| Auth | JWT (PyJWT) + scrypt password hashing | — |
| Real-time | WebSocket (native FastAPI) | — |
| RAG | Custom local embedder (TF-IDF + cosine) | — |

### Integrations (configured but not all live)
| Integration | Status |
|-------------|--------|
| WhatsApp Cloud API (Meta) | Adapter written, needs env vars |
| SMS (generic REST) | Adapter written, needs config |
| SMTP email | Adapter written, needs config |
| Asterisk/Issabel voice | Planned, simulated only |
| EHR system | Planned, blocked on API specs |
| OpenAI / Anthropic LLM | Mock adapter; needs API key |

## Application Modes
| Mode | Purpose | Constraints |
|------|---------|-------------|
| `demo` | Pre-sales demonstration | Synthetic data seeded, simulator enabled, no real messages |
| `sandbox` | Integration testing | Simulator enabled, real data possible |
| `production` | Live deployment | Simulator disabled, JWT secret enforced, demo seed blocked |

## Authentication & Security
- JWT Bearer tokens stored in `sessionStorage`
- Scrypt password hashing (n=2^14, r=8, p=1)
- TOTP-based MFA (optional per user)
- Rate limiting on login (5 attempts, 15-minute lockout)
- Role-based access control (RBAC) with 32 granular permissions
- 14 predefined roles from Super Administrator to Read-only Executive
- CORS restricted to configured origins
- Security headers: X-Content-Type-Options, X-Frame-Options, Referrer-Policy
- Auto-logout on 401 response

## Entry Points
- **Frontend:** `http://localhost:5173` (Vite dev server, proxied to backend)
- **Backend API:** `http://localhost:8000/api/v1/`
- **WebSocket:** `ws://localhost:8000/ws`
- **WhatsApp webhook:** `POST /webhooks/whatsapp`
- **Public webchat:** `POST /public/webchat/session`, `POST /public/webchat/message`
- **Demo login:** `admin@micei.local` / `ChangeMe-Demo-2026`
