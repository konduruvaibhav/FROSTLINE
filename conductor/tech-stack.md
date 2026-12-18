# FROSTLINE — Technology Stack

## Frontend
- **Framework:** Next.js 16 (App Router, TypeScript)
- **Styling:** Tailwind CSS
- **Charts:** Recharts
- **Icons:** Lucide React

## Backend
- **Language:** Python 3.14
- **Framework:** FastAPI + Uvicorn
- **Validation:** Pydantic v2 + `pydantic-settings`
- **Database Driver:** Motor (async MongoDB) + PyMongo
- **Auth & Security:** `PyJWT`, `passlib[bcrypt]` / `bcrypt`, `slowapi` (rate limiting), strict CORS

## AI & Persistent Memory
- **LLM Provider:** Groq (`groq` Python SDK)
- **Primary Model:** `openai/gpt-oss-120b` (configurable via `GROQ_MODEL`, alternative `qwen/qwen3-32b`) with native tool/function calling
- **Memory Engine:** Hindsight (`hindsight-client` Python SDK) targeting Hindsight Cloud (`https://api.hindsight.vectorize.io`) or self-hosted Hindsight (`http://localhost:8888`)

## Database
- **Primary Store:** MongoDB (users, organizations, equipment, incidents, feedback/learning loop records, memory audit logs, agent sessions)

## Testing & QA
- **Backend:** `pytest`, `pytest-asyncio`, `httpx`
- **Frontend:** TypeScript (`tsc --noEmit`), Next.js production build (`npm run build`), Vitest / Playwright or `agent-browser` E2E verification
