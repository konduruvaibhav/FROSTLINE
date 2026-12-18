# FROSTLINE — System Architecture

## 1. Overview
FROSTLINE is a full-stack industrial maintenance intelligence platform built around a **FastAPI** backend, **Next.js (TypeScript)** frontend, **MongoDB** operational database, **Groq** tool-calling LLM inference, and **Hindsight** persistent agent memory.

## 2. High-Level Component Diagram

```
+-------------------------------------------------------------------+
|                   Next.js 16 Frontend (TypeScript)                |
|  Overview | Equipment | Incidents | AI Agent | Repeat-Failure     |
|  Memory Explorer | Analytics | Demo Comparison | Settings         |
+---------------------------------+---------------------------------+
                                  | HTTPS / REST (JWT Bearer or Cookie)
                                  v
+-------------------------------------------------------------------+
|                     FastAPI Backend (Python 3.14)                 |
|  - Auth & RBAC Middleware (Admin, Manager, Technician)            |
|  - Pydantic v2 Request/Response Validation & Input Sanitization   |
|  - Rate Limiting (SlowAPI) & Structured JSON Logging              |
|  - Equipment, Incident, Analytics & Seed Services                 |
|  - Repeat-Failure Intelligence Engine & Learning Loop Service     |
+---------------+---------------------------------+-----------------+
                |                                 |
                v                                 v
+-------------------------------+   +-------------------------------+
|        MongoDB (Motor)        |   |   Hindsight Memory Engine     |
|  - organizations, users       |   |  (hindsight-client SDK)       |
|  - equipment, incidents       |   |  - Bank per Organization      |
|  - feedback_loops             |   |    (org_<org_id>)             |
|  - memory_audit_logs          |   |  - aretain / arecall /        |
|  - agent_sessions             |   |    areflect                   |
+-------------------------------+   +-------------------------------+
                |
                v
+-------------------------------+
|      Groq API (Backend)       |
|  - Model: openai/gpt-oss-120b |
|  - Native Tool Calling        |
|  - Evidence-Grounded Prompts  |
+-------------------------------+
```

## 3. Core Architectural Principles
1. **Strict Secret Isolation:** `GROQ_API_KEY`, `HINDSIGHT_API_KEY`, `MONGODB_URI`, and `JWT_SECRET` live exclusively in backend environment variables. The frontend communicates only with FastAPI endpoints.
2. **Genuine Persistent Memory:** Hindsight (`hindsight-client`) performs real `aretain` and `arecall` operations against Hindsight Cloud (`https://api.hindsight.vectorize.io`) or a configured Hindsight server. MongoDB stores structured operational entities and audit logs of memory operations, never replacing Hindsight retrieval.
3. **Organization-Scoped Isolation:** Every user, equipment item, incident, and Hindsight memory bank (`bank_id = f"frostline-{org_id}"`) is scoped to an organization ID, preventing cross-tenant data or memory leakage.
4. **Honest Degraded States:** `/api/health` checks MongoDB, Groq configuration, and Hindsight reachability independently. If Hindsight or Groq is unavailable or unconfigured, the backend returns explicit structured errors rather than fabricating responses or pretending memory operations succeeded.

## 4. Directory Structure

```
FROSTLINE LLM/
├── backend/
│   ├── app/
│   │   ├── core/          # config, security, logging, rate_limit, deps
│   │   ├── db/            # mongodb connection, indexes, seed script
│   │   ├── models/        # Pydantic schemas (auth, equipment, incident, agent, memory, analytics)
│   │   ├── routers/       # FastAPI route handlers
│   │   ├── services/      # hindsight_service, groq_agent, repeat_failure, analytics
│   │   └── main.py        # FastAPI app entrypoint
│   ├── tests/             # pytest unit & integration tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js App Router pages
│   │   ├── components/    # Reusable UI, charts, forms, agent & memory components
│   │   ├── lib/           # API client, auth context, types
│   │   └── styles/        # Tailwind & industrial theme tokens
│   └── package.json
├── conductor/             # SDD specs, plans, tracks, styleguides
├── .env.example
└── README.md
```
