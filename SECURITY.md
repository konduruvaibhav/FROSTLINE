# FROSTLINE — Security Architecture

## 1. Secret Management
- All secrets (`GROQ_API_KEY`, `HINDSIGHT_API_KEY`, `MONGODB_URI`, `JWT_SECRET`) are loaded exclusively on the FastAPI backend via `pydantic-settings`.
- Zero API keys exist in frontend source code, `NEXT_PUBLIC_*` environment variables, `localStorage`, or `sessionStorage`.
- `.env` is excluded via `.gitignore`; only `.env.example` with placeholders is committed.
- `SecretRedactingFilter` in `backend/app/core/logging.py` redacts `gsk_*`, `hsk_*`, Bearer tokens, and MongoDB credentials from application logs.

## 2. Authentication & Authorization
- Passwords are hashed with `bcrypt` (12 salt rounds).
- Sessions issue signed HS256 JWTs delivered via `HttpOnly`, `SameSite=Lax` cookies (`Secure` in production) and accepted via `Authorization: Bearer`.
- Role-Based Access Control (`Administrator`, `Maintenance Manager`, `Field Technician`) restricts destructive and administrative routes (`/api/equipment/{id}` DELETE, `/api/demo/seed`, `/api/demo/reset`).
- All database queries and Hindsight memory banks are scoped by `organization_id` from the verified JWT/user record.

## 3. Input Validation, CORS & Rate Limiting
- All request payloads are validated with Pydantic v2 schemas and sanitized via `sanitize_text` (control-character stripping, length bounds, HTML escaping).
- CORS is restricted to `FRONTEND_URL`.
- `SlowAPI` enforces rate limits on authentication (`/api/auth/register`, `/api/auth/login`) and AI agent endpoints (`/api/agent/*`).
