# FROSTLINE — Persistent Memory Intelligence for Industrial Field Service

> *"Every repair teaches FROSTLINE something. Every future repair benefits from what it has learned."*

FROSTLINE is a production-oriented industrial maintenance intelligence platform. It combines a **FastAPI** backend, **Next.js (TypeScript)** operations console, **MongoDB** operational store, **Groq** tool-calling LLM inference (`openai/gpt-oss-120b`), and **Hindsight** (`hindsight-client`) persistent agent memory.

## The Problem
Industrial maintenance teams repeatedly investigate similar equipment failures because prior incidents, failed troubleshooting attempts, and verified resolutions are scattered across disconnected logs. Without persistent operational memory, technicians repeat ineffective repairs.

## How FROSTLINE Solves It
1. **Hindsight Persistent Memory (`aretain` / `arecall`):** Every verified repair intervention and outcome is retained in an organization-isolated Hindsight memory bank (`frostline-<org_id>`). When a new incident occurs, FROSTLINE recalls relevant historical experiences across the same unit and peer units.
2. **Repeat-Failure Intelligence Engine:** Contrasts previously failed interventions against verified successful interventions and separates same-equipment from peer-equipment evidence.
3. **Groq Tool-Calling Agent:** Uses `openai/gpt-oss-120b` (or `qwen/qwen3-32b`) with backend-controlled tools (`recall_hindsight_memories`, `get_equipment_profile`, `get_equipment_incident_history`) and strictly distinguishes historical facts from unverified hypotheses.
4. **Before-Memory vs After-Memory Comparison:** Executes live dual-path comparisons showing Scenario A (stateless LLM without memory) vs Scenario B (Hindsight-grounded FROSTLINE).

## Architecture
See [ARCHITECTURE.md](./ARCHITECTURE.md), [DATABASE_SCHEMA.md](./DATABASE_SCHEMA.md), [API_DOCUMENTATION.md](./API_DOCUMENTATION.md), [HINDSIGHT_INTEGRATION.md](./HINDSIGHT_INTEGRATION.md), and [SECURITY.md](./SECURITY.md).

## Quick Start

### 1. Configure Environment
Copy `.env.example` to `.env` in the repository root and fill in your credentials:
- `MONGODB_URI`
- `GROQ_API_KEY`
- `HINDSIGHT_API_KEY` & `HINDSIGHT_BASE_URL`
- `JWT_SECRET` (32+ random characters)

### 2. Start Backend (FastAPI)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 3. Start Frontend (Next.js)
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. See [DEMO_GUIDE.md](./DEMO_GUIDE.md) for the step-by-step demonstration flow.
