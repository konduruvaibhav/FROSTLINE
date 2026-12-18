"""Comprehensive automated backend tests for FROSTLINE."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from app.models.memory import MemoryRecallResponse, MemoryRetainResponse, RecalledMemoryItem
from app.services.hindsight_service import hindsight_service


async def _register_and_login(
    client,
    email: str = "tech1@frostline.io",
    role: str = "Field Technician",
    org_id: str = "org-test-1",
) -> dict:
    resp = await client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": email,
            "password": "StrongPassword!123",
            "role": role,
            "organization_id": org_id,
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_auth_lifecycle_and_rbac(client):
    assert (await client.get("/api/equipment")).status_code == 401

    tech_headers = await _register_and_login(
        client, "tech@test.io", "Field Technician", "org-a"
    )
    me = await client.get("/api/auth/me", headers=tech_headers)
    assert me.status_code == 200
    assert me.json()["role"] == "Field Technician"

    bad_login = await client.post(
        "/api/auth/login",
        json={"email": "tech@test.io", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    ok_login = await client.post(
        "/api/auth/login",
        json={"email": "tech@test.io", "password": "StrongPassword!123"},
    )
    assert ok_login.status_code == 200

    eq_resp = await client.post(
        "/api/equipment",
        headers=tech_headers,
        json={
            "equipment_id": "CR-104",
            "name": "Commercial Refrigeration Unit CR-104",
            "category": "Commercial Refrigeration",
            "manufacturer": "ThermoKing",
            "model": "TK-4800X",
            "serial_number": "SN-104",
            "installation_date": datetime.now(timezone.utc).isoformat(),
            "location": "Cold Bay A",
            "operating_environment": "2C humid",
        },
    )
    assert eq_resp.status_code == 201

    del_resp = await client.delete("/api/equipment/CR-104", headers=tech_headers)
    assert del_resp.status_code == 403

    mgr_headers = await _register_and_login(
        client, "mgr@test.io", "Maintenance Manager", "org-a"
    )
    assert (
        await client.delete("/api/equipment/CR-104", headers=mgr_headers)
    ).status_code == 204


@pytest.mark.asyncio
async def test_organization_isolation(client):
    org_a = await _register_and_login(client, "a@test.io", "Administrator", "org-alpha")
    org_b = await _register_and_login(client, "b@test.io", "Administrator", "org-beta")

    await client.post(
        "/api/equipment",
        headers=org_a,
        json={
            "equipment_id": "CR-104",
            "name": "Alpha Unit",
            "category": "Commercial Refrigeration",
            "manufacturer": "ThermoKing",
            "model": "TK-1",
            "serial_number": "SN-A1",
            "installation_date": datetime.now(timezone.utc).isoformat(),
            "location": "Alpha Bay",
            "operating_environment": "2C",
        },
    )

    assert (await client.get("/api/equipment/CR-104", headers=org_b)).status_code == 404
    assert (await client.get("/api/equipment", headers=org_b)).json() == []


@pytest.mark.asyncio
async def test_incident_lifecycle_and_hindsight_retain(client, monkeypatch):
    headers = await _register_and_login(
        client, "tech2@test.io", "Field Technician", "org-h"
    )
    await client.post(
        "/api/equipment",
        headers=headers,
        json={
            "equipment_id": "CR-104",
            "name": "CR-104 Unit",
            "category": "Commercial Refrigeration",
            "manufacturer": "ThermoKing",
            "model": "TK-4800X",
            "serial_number": "SN-104",
            "installation_date": datetime.now(timezone.utc).isoformat(),
            "location": "Bay A",
            "operating_environment": "2C",
        },
    )

    inc1 = await client.post(
        "/api/incidents",
        headers=headers,
        json={
            "equipment_id": "CR-104",
            "reported_symptoms": ["Temperature fluctuations"],
            "description": "Temp spiked after defrost.",
            "severity": "High",
            "fault_category": "Drainage / Defrost",
        },
    )
    assert inc1.status_code == 201
    inc1_id = inc1.json()["incident_id"]
    assert inc1.json()["is_repeat_incident"] is False

    monkeypatch.setattr(
        hindsight_service,
        "retain_incident_memory",
        AsyncMock(
            return_value=MemoryRetainResponse(
                success=True,
                bank_id="frostline-org-h",
                document_id=f"CR-104-{inc1_id}",
                latency_ms=42,
            )
        ),
    )

    resolved = await client.post(
        f"/api/incidents/{inc1_id}/resolve",
        headers=headers,
        json={
            "intervention_performed": "Cleaned blocked drainage line",
            "resolution_summary": "Returned to 2C normal operation",
            "outcome_succeeded": True,
            "verification_status": "Verified Success",
            "recommendation_accepted": True,
            "retain_to_hindsight": True,
        },
    )
    assert resolved.status_code == 200
    body = resolved.json()
    assert body["incident"]["status"] == "Resolved"
    assert body["incident"]["hindsight_retained"] is True

    inc2 = await client.post(
        "/api/incidents",
        headers=headers,
        json={
            "equipment_id": "CR-104",
            "reported_symptoms": ["Temperature fluctuations after defrost"],
            "description": "Repeat issue",
            "severity": "High",
        },
    )
    assert inc2.status_code == 201
    assert inc2.json()["is_repeat_incident"] is True


@pytest.mark.asyncio
async def test_repeat_failure_intelligence_and_analytics(client, monkeypatch):
    headers = await _register_and_login(
        client, "mgr2@test.io", "Maintenance Manager", "org-rf"
    )
    for eq_id in ("CR-104", "CR-109"):
        await client.post(
            "/api/equipment",
            headers=headers,
            json={
                "equipment_id": eq_id,
                "name": f"Unit {eq_id}",
                "category": "Commercial Refrigeration",
                "manufacturer": "ThermoKing",
                "model": "TK-4800X",
                "serial_number": f"SN-{eq_id}",
                "installation_date": datetime.now(timezone.utc).isoformat(),
                "location": "Bay",
                "operating_environment": "2C",
            },
        )

    monkeypatch.setattr(
        hindsight_service,
        "retain_incident_memory",
        AsyncMock(
            return_value=MemoryRetainResponse(
                success=False,
                bank_id="frostline-org-rf",
                error="HINDSIGHT_API_KEY not configured",
            )
        ),
    )

    i1_resp = await client.post(
        "/api/incidents",
        headers=headers,
        json={
            "equipment_id": "CR-104",
            "reported_symptoms": ["Temperature fluctuations"],
            "description": "First occurrence",
            "severity": "High",
        },
    )
    i1 = i1_resp.json()["incident_id"]
    await client.post(
        f"/api/incidents/{i1}/resolve",
        headers=headers,
        json={
            "intervention_performed": "Temperature sensor replacement",
            "resolution_summary": "Issue returned after 48h",
            "outcome_succeeded": False,
            "verification_status": "Verified Failed",
        },
    )

    i2_resp = await client.post(
        "/api/incidents",
        headers=headers,
        json={
            "equipment_id": "CR-109",
            "reported_symptoms": ["Temperature fluctuations after defrost"],
            "description": "Peer unit occurrence",
            "severity": "Medium",
        },
    )
    i2 = i2_resp.json()["incident_id"]
    await client.post(
        f"/api/incidents/{i2}/resolve",
        headers=headers,
        json={
            "intervention_performed": "Drainage system cleaning",
            "resolution_summary": "Resolved permanently",
            "outcome_succeeded": True,
            "verification_status": "Verified Success",
        },
    )

    monkeypatch.setattr(
        hindsight_service,
        "recall_memories",
        AsyncMock(
            return_value=MemoryRecallResponse(
                success=True,
                bank_id="frostline-org-rf",
                query="CR-104",
                results=[
                    RecalledMemoryItem(
                        memory_id="m1",
                        text="CR-104 sensor replacement failed; CR-109 drainage cleaning succeeded.",
                        document_id="CR-104-INC1",
                    )
                ],
                latency_ms=35,
            )
        ),
    )

    rf = await client.post(
        "/api/analytics/repeat-failures/analyze",
        headers=headers,
        json={
            "equipment_id": "CR-104",
            "symptoms": ["Temperature fluctuations after defrost"],
        },
    )
    assert rf.status_code == 200
    data = rf.json()
    assert len(data["failed_interventions"]) == 1
    assert len(data["successful_interventions"]) == 1
    assert data["failed_interventions"][0]["intervention"] == "Temperature sensor replacement"
    assert data["successful_interventions"][0]["intervention"] == "Drainage system cleaning"

    overview = await client.get("/api/analytics/overview", headers=headers)
    assert overview.status_code == 200
    assert overview.json()["total_equipment"] == 2


@pytest.mark.asyncio
async def test_hindsight_service_honest_failure_when_unconfigured(fake_db, monkeypatch):
    monkeypatch.setenv("HINDSIGHT_API_KEY", "")
    from app.core.config import get_settings

    get_settings.cache_clear()
    hindsight_service._client = None

    retain_res = await hindsight_service.retain_incident_memory(
        organization_id="org-unconf",
        equipment_id="CR-104",
        incident_id="INC-1",
        incident_summary="Temp spike",
        investigation="Checked",
        intervention="Drain cleaned",
        outcome="Resolved",
        outcome_succeeded=True,
        verification_status="Verified Success",
    )
    assert retain_res.success is False
    assert "HINDSIGHT_API_KEY" in (retain_res.error or "")

    recall_res = await hindsight_service.recall_memories(
        organization_id="org-unconf",
        query="CR-104 temp spike",
        equipment_id="CR-104",
    )
    assert recall_res.success is False
    assert recall_res.results == []
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_firebase_id_token_verification_and_sync(client, monkeypatch):
    from app.core import deps
    from app.routers import auth as auth_router

    fake_claims = {
        "uid": "fb-uid-999",
        "email": "firebase.tech@frostline.io",
        "name": "Firebase Tech",
    }

    monkeypatch.setattr(deps, "verify_firebase_id_token", lambda tok: fake_claims)
    monkeypatch.setattr(auth_router, "verify_firebase_id_token", lambda tok: fake_claims)

    # Sync profile with Firebase Bearer token
    sync_resp = await client.post(
        "/api/auth/firebase/sync",
        headers={"Authorization": "Bearer fake-firebase-id-token"},
        json={
            "name": "Firebase Tech",
            "role": "Maintenance Manager",
            "organization_id": "org-fb-1",
        },
    )
    assert sync_resp.status_code == 200, sync_resp.text
    assert sync_resp.json()["email"] == "firebase.tech@frostline.io"
    assert sync_resp.json()["role"] == "Maintenance Manager"
    assert sync_resp.json()["organization_id"] == "org-fb-1"

    # Access protected endpoints using Firebase Bearer token
    me_resp = await client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer fake-firebase-id-token"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "firebase.tech@frostline.io"

    eq_resp = await client.get(
        "/api/equipment",
        headers={"Authorization": "Bearer fake-firebase-id-token"},
    )
    assert eq_resp.status_code == 200

    # Invalid Firebase token is rejected
    def _raise_invalid(_tok):
        raise ValueError("Invalid token")

    monkeypatch.setattr(deps, "verify_firebase_id_token", _raise_invalid)
    bad_resp = await client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer bad-firebase-token"},
    )
    assert bad_resp.status_code == 401
