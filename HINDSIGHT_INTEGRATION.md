# FROSTLINE — Hindsight Integration Architecture

## 1. Official SDK & Client Configuration
FROSTLINE uses the official `hindsight-client` Python SDK (`>=1.3.2`) in `backend/app/services/hindsight_service.py`:

```python
from hindsight_client import Hindsight

client = Hindsight(
    base_url=settings.hindsight_base_url,  # https://api.hindsight.vectorize.io or http://localhost:8888
    api_key=settings.hindsight_api_key,
    timeout=30.0,
)
```

## 2. Organization-Scoped Bank Isolation
Each organization maps to a dedicated Hindsight memory bank:
- `bank_id = f"frostline-{slug(organization_id)}"`
- Ensures private maintenance histories cannot leak across customer organizations.

## 3. Retain Operation (`aretain`)
Triggered when:
- A technician resolves/verifies an incident via `POST /api/incidents/{incident_id}/resolve`
- A user explicitly retains an experience via `POST /api/memory/retain`
- The demo seeder (`POST /api/demo/seed`) populates synthetic historical incidents

Each retained memory includes structured fields (`Equipment ID`, `Incident ID`, `Incident`, `Environmental Conditions`, `Investigation`, `Intervention`, `Outcome`, `Verification Status`, `Timestamp`), entity metadata (`{"name": equipment_id, "type": "Equipment"}`), and tags (`equipment:<id>`, `org:<org_id>`, `outcome:success|failed|unverified`).

## 4. Recall Operation (`arecall`)
Triggered when:
- The FROSTLINE AI Agent investigates a query or incident (`POST /api/agent/chat`, `POST /api/agent/analyze-incident`, `POST /api/agent/compare-memory`)
- The Repeat-Failure Intelligence Engine analyzes an asset (`POST /api/analytics/repeat-failures/analyze`)
- A user queries the Memory Explorer (`POST /api/memory/recall`) or views an Equipment Detail page (`GET /api/memory/equipment/{equipment_id}`)

## 5. Honest Failure & Audit Trail
Every `aretain` and `arecall` call logs an immutable audit record in MongoDB (`memory_audit_logs`) with operation type, bank ID, equipment ID, latency, result count, and any error. If `HINDSIGHT_API_KEY` is missing or the Hindsight API is unreachable, FROSTLINE explicitly reports the failure and never fabricates memory results.
