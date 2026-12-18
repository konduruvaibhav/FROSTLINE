# FROSTLINE — REST API Documentation

All protected endpoints require an authenticated session (`HttpOnly` cookie `frostline_token` or `Authorization: Bearer <jwt>`). FastAPI also serves interactive OpenAPI documentation at `/docs`.

## Health
- `GET /api/health` — Live status of Backend, MongoDB, Groq configuration, and Hindsight connectivity.

## Authentication
- `POST /api/auth/register` — Register a user (`Administrator`, `Maintenance Manager`, `Field Technician`) and set session cookie.
- `POST /api/auth/login` — Authenticate email/password and set session cookie.
- `POST /api/auth/logout` — Clear session cookie.
- `GET /api/auth/me` — Return current authenticated user.

## Equipment
- `GET /api/equipment` — List organization equipment (filters: `category`, `status`, `search`).
- `POST /api/equipment` — Register new equipment.
- `GET /api/equipment/{equipment_id}` — Get equipment details with live incident counts.
- `PATCH /api/equipment/{equipment_id}` — Update equipment fields or status.
- `DELETE /api/equipment/{equipment_id}` — Delete equipment (`Administrator` or `Maintenance Manager` only).

## Incidents
- `GET /api/incidents` — List incidents (filters: `equipment_id`, `status`, `severity`).
- `POST /api/incidents` — Report a new incident (auto-detects `is_repeat_incident`).
- `GET /api/incidents/{incident_id}` — Get incident details.
- `PATCH /api/incidents/{incident_id}` — Update status or investigation notes.
- `POST /api/incidents/{incident_id}/resolve` — Record intervention, verification status, learning loop event, and trigger Hindsight `aretain`.

## AI Agent (Groq + Hindsight)
- `POST /api/agent/chat` — Natural-language investigation with Hindsight recall and Groq tool calling.
- `POST /api/agent/analyze-incident` — Investigate a specific incident ID.
- `POST /api/agent/compare-memory` — Execute Scenario A (Without Memory) vs Scenario B (With Hindsight Memory).
- `GET /api/agent/sessions` — List recent agent conversation sessions.

## Hindsight Memory Explorer
- `POST /api/memory/retain` — Explicitly retain an operational experience to Hindsight.
- `POST /api/memory/recall` — Execute a live Hindsight recall query.
- `GET /api/memory/activity` — Retrieve Hindsight retain/recall audit logs.
- `GET /api/memory/equipment/{equipment_id}` — Recall Hindsight memories for a specific asset.

## Analytics & Repeat-Failure Intelligence
- `GET /api/analytics/overview` — Live KPIs, activity trends, fault categories, and equipment reliability.
- `GET /api/analytics/incidents` — Intervention outcomes, learning loop counts, and technician activity.
- `GET /api/analytics/repeat-failures` — Repeat-Failure analysis by query params.
- `POST /api/analytics/repeat-failures/analyze` — Repeat-Failure analysis for specific symptoms.

## Demonstration Controls
- `POST /api/demo/seed` — Idempotently seed synthetic dataset & retain memories (`Admin`/`Manager`).
- `POST /api/demo/reset` — Delete only `is_synthetic: true` records (`Admin`/`Manager`).
