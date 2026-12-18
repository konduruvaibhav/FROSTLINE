# FROSTLINE — Product Guidelines

## Design Direction
- **Aesthetic:** Industrial enterprise SaaS — dark, calm, high-contrast graphite surfaces with precise technical typography and one restrained accent.
- **Visual Discipline:** No generic AI purple gradients, no glowing cards, no emoji navigation, no decorative 3D animations, and no fabricated metrics.
- **Data Integrity:** Every statistic, chart series, memory timestamp, and relevance indicator must come from real backend/Hindsight responses. Clearly label synthetic demonstration records and calculated metrics.
- **Safety & Epistemic Rigor:** Never present an unverified hypothesis or unconfirmed repair as a verified fact. All AI recommendations remain subject to technician verification and safety procedures.

## Engineering Principles
- **Security First:** Zero secrets in frontend code, `localStorage`, `sessionStorage`, or `NEXT_PUBLIC_*` variables. All Groq, Hindsight, and MongoDB calls execute exclusively on the FastAPI backend.
- **Honest Error Handling:** Never silently fake success when Hindsight, Groq, or MongoDB fails. Surface explicit service health and actionable error states.
- **API & Schema Consistency:** Pydantic v2 schemas on the backend paired with strict TypeScript interfaces on the frontend.
