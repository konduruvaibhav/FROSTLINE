# FROSTLINE — Testing & Verification Guide

## 1. Backend Automated Tests (`pytest`)
Tests in `backend/tests/test_frostline_backend.py` cover:
- Authentication lifecycle, invalid credentials, and RBAC enforcement (`Field Technician` vs `Maintenance Manager`)
- Multi-tenant organization isolation
- Equipment CRUD and duplicate prevention
- Incident creation, repeat-incident flagging, resolution, and Hindsight retain integration
- Repeat-Failure Intelligence Engine (failed vs successful interventions across `CR-104` and `CR-109`)
- Hindsight honest failure handling when `HINDSIGHT_API_KEY` is unconfigured

Run:
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

## 2. Frontend Typecheck & Production Build
```powershell
cd frontend
npx tsc --noEmit
npm run build
```

## 3. End-to-End Browser Verification
With backend (`:8000`) and frontend (`:3000`) running and `.env` configured:
1. Register or sign in on `/login`
2. Open `/dashboard` and load the demo dataset (if empty)
3. Inspect `/equipment/CR-104`
4. Report a new incident on `/incidents`
5. Investigate on `/agent` and verify Hindsight recall results
6. Record verified outcome on `/incidents` and confirm new `retain` audit log on `/memory`
7. Run Scenario A vs Scenario B on `/demo`
