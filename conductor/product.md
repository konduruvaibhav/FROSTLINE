# FROSTLINE — Product Definition

## Vision
FROSTLINE is a persistent-memory AI intelligence platform for industrial field-service and maintenance teams. Every repair teaches FROSTLINE something, and every future repair benefits from what it has learned.

## Problem Statement
Industrial maintenance teams repeatedly investigate similar equipment failures because historical incident reports, troubleshooting attempts, failed interventions, and verified resolutions are scattered across disconnected logs and technician memory. Without persistent operational memory, technicians repeat ineffective repairs and lose institutional knowledge.

## Core Capabilities
1. **Authentication & RBAC:** Secure JWT-based authentication with Administrator, Maintenance Manager, and Field Technician roles, plus organization-scoped data and memory isolation.
2. **Operations Dashboard:** Real-time metrics from MongoDB (equipment count, active/resolved/repeated incidents, pending technician actions, reliability overview, activity trends, recurring fault categories).
3. **Equipment Intelligence:** Full lifecycle registry for industrial assets (e.g., CR-104, CR-109, PMP-201, HVAC-302) with incident timelines, repair records, and linked Hindsight memories.
4. **Incident Management:** Structured incident reporting, status workflow (`Reported`, `Under Investigation`, `Awaiting Technician Feedback`, `Resolved`, `Reopened`), investigation notes, and verified resolution tracking.
5. **FROSTLINE AI Agent (Groq):** Tool-calling maintenance agent powered by `openai/gpt-oss-120b` on Groq that retrieves Hindsight memories, separates historical facts from hypotheses, cites incident references, and recommends technician checks.
6. **Hindsight Memory Engine:** Genuine `hindsight-client` integration (`aretain`, `arecall`, `areflect`) organized by organization/equipment bank isolation, plus a transparent Memory Explorer.
7. **Repeat-Failure Intelligence Engine:** Signature engine that compares new symptoms against historical incidents on the same and similar equipment, contrasting failed vs. successful interventions.
8. **Learning Loop & Before/After Demonstration:** Visual learning-loop tracking and a live side-by-side comparison of Without-Memory vs. With-Hindsight-Memory execution paths.
