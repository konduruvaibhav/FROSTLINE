# FROSTLINE — Demonstration Guide

## Reproducible End-to-End Demo Flow

1. **Sign In:** Open `http://localhost:3000/login` and sign in (or register a Field Technician / Maintenance Manager in `org-frostline-demo`).
2. **Seed Demonstration Dataset:** On `/dashboard` (or `/settings`), click **Load demo dataset** (or call `POST /api/demo/seed`). This idempotently creates 15 synthetic equipment units (`CR-104`, `CR-109`, `PMP-201`, `HVAC-302`, etc.), 30 historical incidents, and retains the historical repair experiences into Hindsight.
3. **Inspect Asset `CR-104`:** Navigate to `/equipment/CR-104` to view its specifications, incident timeline (`INC-SYN-001` sensor replacement failed; `INC-SYN-002` drainage cleaning resolved), and recalled Hindsight memories.
4. **Repeat-Failure Intelligence:** Open `/repeat-failure` for `CR-104` with symptom `Temperature fluctuations after defrost`. Observe how FROSTLINE separates unsuccessful interventions (`Temperature sensor replacement`) from verified successful interventions (`Drainage system cleaning`) across `CR-104` and peer unit `CR-109`.
5. **Investigate with FROSTLINE AI Agent:** Open `/agent`, select `CR-104`, and ask:
   *"CR-104 is experiencing temperature fluctuations again after defrost. What happened during previous service visits, what failed, and what should we check?"*
   Inspect the recalled Hindsight memories panel and the distinction between historical facts, failed interventions, verified fixes, and unverified hypotheses.
6. **Before-Memory vs After-Memory Comparison:** Open `/demo` and click **Run Live Memory Comparison** to execute Scenario A (Without Memory) alongside Scenario B (With Hindsight Memory) in real time.
7. **Close the Learning Loop:** Open `/incidents`, report a new incident on `CR-104`, click **Verify & Resolve**, record the intervention, and verify in `/memory` (Memory Explorer) that the new `retain` operation succeeded and is immediately available to future `recall` queries.
