"""Idempotent synthetic demonstration dataset seeder for FROSTLINE.

Populates MongoDB with 15 equipment assets and 30 historical maintenance incidents
(all clearly flagged `is_synthetic: True`) and retains historical operational
memories into Hindsight via the official `hindsight-client` SDK.
"""

from datetime import datetime, timedelta, timezone
import logging

from app.core.security import hash_password
from app.db.mongodb import get_database
from app.models.equipment import EquipmentStatus
from app.models.incident import IncidentSeverity, IncidentStatus, VerificationStatus
from app.services.hindsight_service import hindsight_service

logger = logging.getLogger(__name__)

DEMO_ORG_ID = "org-frostline-demo"


def _build_equipment_seed(now: datetime) -> list[dict]:
    specs = [
        ("CR-104", "Commercial Refrigeration Unit CR-104", "Commercial Refrigeration", "ThermoKing Industrial", "TK-4800X", "SN-CR104-8821", "Cold Storage Bay A", "2°C ambient, high humidity", EquipmentStatus.DEGRADED),
        ("CR-109", "Commercial Refrigeration Unit CR-109", "Commercial Refrigeration", "ThermoKing Industrial", "TK-4800X", "SN-CR109-8840", "Cold Storage Bay B", "2°C ambient, high humidity", EquipmentStatus.OPERATIONAL),
        ("CR-112", "Blast Chiller Unit CR-112", "Commercial Refrigeration", "Carrier Commercial", "BC-920", "SN-CR112-4410", "Processing Line 1", "4°C washdown zone", EquipmentStatus.OPERATIONAL),
        ("CR-115", "Walk-In Freezer CR-115", "Commercial Refrigeration", "Hussmann", "WF-310", "SN-CR115-1029", "Frozen Dispatch Dock", "-18°C continuous", EquipmentStatus.OPERATIONAL),
        ("PMP-201", "Industrial Chilled Water Pump PMP-201", "Industrial Water Pump", "Grundfos", "CRN-64-2", "SN-PMP201-7712", "Mechanical Room 1", "22°C, 65% RH, continuous duty", EquipmentStatus.OPERATIONAL),
        ("PMP-204", "Condenser Booster Pump PMP-204", "Industrial Water Pump", "Grundfos", "CRN-45-3", "SN-PMP204-7755", "Mechanical Room 1", "24°C, vibration-isolated", EquipmentStatus.UNDER_MAINTENANCE),
        ("PMP-209", "Glycol Circulation Pump PMP-209", "Industrial Water Pump", "Flowserve", "D820", "SN-PMP209-3301", "Chiller Plant East", "18°C, glycol loop", EquipmentStatus.OPERATIONAL),
        ("HVAC-302", "Commercial Rooftop HVAC Unit HVAC-302", "Commercial HVAC", "Trane", "Voyager-TCD", "SN-HVAC302-5519", "Roof Sector North", "Outdoor, -5°C to 38°C", EquipmentStatus.OPERATIONAL),
        ("HVAC-305", "Cleanroom Air Handler HVAC-305", "Commercial HVAC", "York", "AHU-900", "SN-HVAC305-5582", "Packaging Wing", "Filtered positive pressure", EquipmentStatus.OPERATIONAL),
        ("HVAC-308", "Dehumidification Unit HVAC-308", "Commercial HVAC", "Munters", "MX-4500", "SN-HVAC308-9012", "Dry Storage Vault", "35% RH target", EquipmentStatus.DEGRADED),
        ("CMP-401", "Rotary Screw Air Compressor CMP-401", "Air Compressor", "Atlas Copco", "GA-55VSD", "SN-CMP401-6102", "Utility Bay West", "28°C, dusty intake", EquipmentStatus.OPERATIONAL),
        ("CMP-404", "Ammonia Refrigeration Compressor CMP-404", "Air Compressor", "Bitzer", "OSNA-7471", "SN-CMP404-6199", "Compressor Gallery", "15°C ventilated", EquipmentStatus.OPERATIONAL),
        ("CHL-501", "Centrifugal Process Chiller CHL-501", "Process Chiller", "York", "YK-EP", "SN-CHL501-2204", "Chiller Plant Main", "20°C indoor plant", EquipmentStatus.OPERATIONAL),
        ("CHL-503", "Secondary Glycol Chiller CHL-503", "Process Chiller", "Trane", "CGAM-120", "SN-CHL503-2289", "Chiller Plant East", "Outdoor pad", EquipmentStatus.OPERATIONAL),
        ("GEN-601", "Standby Diesel Generator GEN-601", "Power Generation", "Caterpillar", "C15-500kW", "SN-GEN601-9941", "North Yard Enclosure", "Outdoor weatherproof", EquipmentStatus.OPERATIONAL),
    ]
    rows = []
    for idx, (eq_id, name, cat, mfr, model, sn, loc, env, st) in enumerate(specs):
        rows.append(
            {
                "equipment_id": eq_id,
                "organization_id": DEMO_ORG_ID,
                "name": name,
                "category": cat,
                "manufacturer": mfr,
                "model": model,
                "serial_number": sn,
                "installation_date": now - timedelta(days=900 - idx * 35),
                "location": loc,
                "operating_environment": env,
                "status": st.value,
                "notes": "Synthetic demonstration asset.",
                "is_synthetic": True,
                "created_at": now - timedelta(days=180),
                "updated_at": now,
            }
        )
    return rows


def _build_incidents_seed(now: datetime) -> list[dict]:
    # 30 realistic historical incidents; first 3 encode the signature CR-104/CR-109 pattern
    raw = [
        ("INC-SYN-001", "CR-104", "Commercial Refrigeration", ["Temperature fluctuations", "Post-defrost warm spike"], "Box temperature rose +4.5C following scheduled defrost cycle.", "High", "Thermal / Defrost", "Resolved", 95, "Marcus Vance", "Replaced primary evaporator temperature sensor.", "Sensor replacement did not resolve; temperature fluctuations returned after 48 hours.", False, VerificationStatus.VERIFIED_FAILED, False),
        ("INC-SYN-002", "CR-104", "Commercial Refrigeration", ["Temperature fluctuations after defrost", "Ice buildup near pan"], "Recurring temperature spike immediately after defrost termination.", "High", "Drainage / Defrost", "Resolved", 72, "Elena Rostova", "Cleared blocked condensate drainage line and flushed drain trap.", "Equipment returned to normal 2C operation; verified no recurrence over 30-day follow-up.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-003", "CR-109", "Commercial Refrigeration", ["Temperature fluctuations", "Slow pull-down after defrost"], "Similar post-defrost temperature drift observed in Bay B.", "Medium", "Drainage / Defrost", "Resolved", 54, "Elena Rostova", "Cleaned condensate drainage system and cleared biofilm blockage.", "Resolved immediately; box temperature stabilized within 20 minutes.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-004", "CR-104", "Commercial Refrigeration", ["Temperature fluctuations after defrost", "Condensate drip alarm"], "Current active repeat incident: temperature fluctuating +3.8C after defrost cycle.", "High", "Drainage / Defrost", "Reported", 1, "David Kim", None, None, None, VerificationStatus.UNVERIFIED, True),
        ("INC-SYN-005", "CR-112", "Commercial Refrigeration", ["Frost buildup on evaporator", "Reduced airflow"], "Evaporator coil frosting restricting blast chiller airflow.", "Medium", "Thermal / Defrost", "Resolved", 120, "Marcus Vance", "Adjusted defrost termination thermostat and cleared fan shroud.", "Normal airflow and pull-down restored.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-006", "CR-115", "Commercial Refrigeration", ["Door seal condensation", "Compressor short-cycling"], "Warm air infiltration causing frequent compressor starts.", "Low", "Mechanical Seal", "Resolved", 110, "David Kim", "Replaced perimeter magnetic door gasket and adjusted hinges.", "Short-cycling eliminated.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-007", "PMP-201", "Industrial Water Pump", ["Cavitation noise", "Discharge pressure drop"], "Intermittent cavitation and 18% discharge pressure loss.", "High", "Hydraulic / Cavitation", "Resolved", 105, "Elena Rostova", "Cleaned clogged suction strainer and bled air from casing.", "Nominal 4.2 bar discharge pressure restored.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-008", "PMP-201", "Industrial Water Pump", ["High bearing vibration", "Elevated motor temperature"], "Bearing housing vibration exceeded 6.5 mm/s RMS.", "High", "Bearing / Alignment", "Resolved", 65, "Marcus Vance", "Replaced drive-end ball bearing and laser-aligned coupling.", "Vibration dropped to 1.4 mm/s RMS.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-009", "PMP-204", "Industrial Water Pump", ["Mechanical seal weep", "Low seal flush pressure"], "Coolant weeping from mechanical seal gland.", "Medium", "Mechanical Seal", "Under Investigation", 4, "David Kim", "Inspected seal faces; awaiting replacement cartridge.", "Temporary containment in place.", None, VerificationStatus.UNVERIFIED, False),
        ("INC-SYN-010", "PMP-209", "Industrial Water Pump", ["Glycol flow alarm", "VFD overcurrent trip"], "Pump VFD tripped on overcurrent during cold start.", "Medium", "Electrical / VFD", "Resolved", 88, "Marcus Vance", "Recalibrated VFD ramp-up torque limit after checking glycol viscosity.", "Smooth startup verified.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-011", "HVAC-302", "Commercial HVAC", ["Warm supply air", "High head pressure"], "Rooftop unit tripping on high condenser pressure.", "High", "Condenser Fouling", "Resolved", 130, "David Kim", "Reset high-pressure switch only without coil cleaning.", "Unit tripped again within 6 hours.", False, VerificationStatus.VERIFIED_FAILED, False),
        ("INC-SYN-012", "HVAC-302", "Commercial HVAC", ["High head pressure", "Dirty condenser fins"], "Repeat high head pressure fault during afternoon peak.", "High", "Condenser Fouling", "Resolved", 125, "Elena Rostova", "Chemically washed condenser coils and verified fan blade pitch.", "Head pressure returned to nominal 210 psi.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-013", "HVAC-305", "Commercial HVAC", ["Differential pressure drop", "Low airflow"], "Cleanroom static pressure fell below 15 Pa.", "Medium", "Filtration", "Resolved", 90, "David Kim", "Replaced loaded HEPA pre-filters and verified VFD speed.", "Static pressure restored to 22 Pa.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-014", "HVAC-308", "Commercial HVAC", ["Humidity spike >48% RH", "Reactivation heater fault"], "Desiccant wheel regeneration temperature below setpoint.", "High", "Thermal / Heater", "Awaiting Technician Feedback", 3, "Marcus Vance", "Reset thermal overload relay and tightened contactor lugs.", "Monitoring 24-hour humidity stability before final sign-off.", None, VerificationStatus.PENDING_FOLLOWUP, False),
        ("INC-SYN-015", "CMP-401", "Air Compressor", ["High oil temperature", "Load/unload cycling"], "Compressor oil temp reached 102C under 80% load.", "High", "Lubrication / Cooling", "Resolved", 100, "Elena Rostova", "Replaced oil thermostatic valve and flushed oil cooler.", "Operating oil temp stabilized at 82C.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-016", "CMP-401", "Air Compressor", ["Intake filter restriction alarm"], "Differential pressure across intake filter exceeded 50 mbar.", "Low", "Filtration", "Resolved", 50, "David Kim", "Replaced intake air filter element.", "Pressure drop normalized.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-017", "CMP-404", "Air Compressor", ["Suction pressure oscillation", "Oil foaming"], "Ammonia compressor suction hunting during load step.", "Medium", "Control / Valve", "Resolved", 80, "Marcus Vance", "Tuned PID gain on suction throttling valve.", "Suction pressure steady.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-018", "CHL-501", "Process Chiller", ["Approach temperature drift", "Reduced cooling capacity"], "Condenser approach temperature rose from 1.5C to 4.2C.", "High", "Heat Exchanger Fouling", "Resolved", 115, "Elena Rostova", "Performed mechanical tube brushing on condenser bundle.", "Approach temperature returned to 1.6C.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-019", "CHL-503", "Process Chiller", ["Flow switch chatter", "Low evaporator delta-T"], "Chiller locked out on intermittent chilled water flow.", "Medium", "Sensor / Flow", "Resolved", 60, "David Kim", "Replaced corroded paddle flow switch and cleaned strainer.", "Zero lockouts over 3 weeks.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-020", "GEN-601", "Power Generation", ["Battery charger fault", "Low cranking voltage"], "Weekly self-test logged low DC bus voltage.", "Medium", "Electrical / Battery", "Resolved", 75, "Marcus Vance", "Replaced degraded 24V AGM starter battery bank.", "Load bank test passed.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-021", "CR-109", "Commercial Refrigeration", ["Evaporator fan noise", "Slight temperature rise"], "Rattling noise from Bay B evaporator fan #2.", "Low", "Bearing / Alignment", "Resolved", 42, "David Kim", "Replaced worn fan motor bearing.", "Noise eliminated.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-022", "CR-112", "Commercial Refrigeration", ["Defrost heater trip", "Breaker open"], "Defrost circuit breaker tripped during night cycle.", "High", "Electrical / Heater", "Resolved", 38, "Elena Rostova", "Replaced shorted tubular defrost heater element.", "Amp draw balanced across phases.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-023", "PMP-204", "Industrial Water Pump", ["Coupling alignment drift", "Minor vibration"], "Annual vibration survey flagged 4.1 mm/s.", "Low", "Bearing / Alignment", "Resolved", 98, "Marcus Vance", "Shimmed motor feet and re-aligned coupling.", "Vibration reduced to 1.1 mm/s.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-024", "HVAC-305", "Commercial HVAC", ["Supply fan belt slip", "Squealing on start"], "Belt squeal during morning ramp-up.", "Low", "Mechanical Drive", "Resolved", 34, "David Kim", "Replaced matched V-belt set and tensioned sheaves.", "Quiet operation restored.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-025", "CMP-404", "Air Compressor", ["Shaft seal oil seep"], "Minor oil misting near shaft seal housing.", "Medium", "Mechanical Seal", "Resolved", 28, "Elena Rostova", "Replaced shaft seal assembly and topped up synthetic oil.", "Zero leaks on pressure test.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-026", "CHL-501", "Process Chiller", ["VGD actuator sluggish", "Capacity limit warning"], "Variable geometry diffuser actuator slow to respond.", "Medium", "Control / Valve", "Resolved", 22, "Marcus Vance", "Lubricated linkage and recalibrated actuator stroke.", "Full modulation restored.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-027", "CHL-503", "Process Chiller", ["Ambient sensor offset", "Fan staging delay"], "Outdoor air sensor reading +6C above actual.", "Low", "Sensor / Calibration", "Resolved", 18, "David Kim", "Replaced shielded outdoor thermistor.", "Fan staging accurate.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-028", "CR-115", "Commercial Refrigeration", ["Drain pan heater cold", "Ice dam at threshold"], "Drain pan heater failed to energize during defrost.", "Medium", "Drainage / Defrost", "Resolved", 14, "Elena Rostova", "Replaced failed drain pan heater tape and tested continuity.", "Drainage flowing freely.", True, VerificationStatus.VERIFIED_SUCCESS, True),
        ("INC-SYN-029", "HVAC-308", "Commercial HVAC", ["Rotor drive belt wear", "Slow desiccant wheel"], "Desiccant rotor RPM dropped below spec.", "Medium", "Mechanical Drive", "Resolved", 48, "Marcus Vance", "Installed new drive belt and tensioner spring.", "Nominal rotor speed verified.", True, VerificationStatus.VERIFIED_SUCCESS, False),
        ("INC-SYN-030", "GEN-601", "Power Generation", ["Coolant level low warning"], "Coolant expansion tank level sensor triggered.", "Low", "Lubrication / Cooling", "Resolved", 10, "David Kim", "Tightened block heater hose clamp and topped up coolant.", "No pressure loss on 30-min run.", True, VerificationStatus.VERIFIED_SUCCESS, True),
    ]

    docs = []
    for (
        inc_id,
        eq_id,
        eq_cat,
        symptoms,
        desc,
        sev,
        fcat,
        st,
        days_ago,
        tech_name,
        interv,
        res,
        ok,
        ver,
        is_rep,
    ) in raw:
        rep_at = now - timedelta(days=days_ago)
        docs.append(
            {
                "incident_id": inc_id,
                "organization_id": DEMO_ORG_ID,
                "equipment_id": eq_id,
                "equipment_name": f"{eq_cat} {eq_id}",
                "equipment_category": eq_cat,
                "reported_symptoms": symptoms,
                "description": desc,
                "severity": sev,
                "fault_category": fcat,
                "status": st,
                "reported_at": rep_at,
                "technician_id": "usr-demo-tech",
                "technician_name": tech_name,
                "environmental_conditions": "Plant operating environment",
                "equipment_operating_state": "In service" if st == "Resolved" else "Degraded",
                "investigation_notes": f"Synthetic historical record for {eq_id}.",
                "intervention_performed": interv,
                "resolution": res,
                "outcome_succeeded": ok,
                "verification_status": ver.value,
                "recommendation_accepted": True if ok is True else None,
                "technician_feedback": res,
                "hindsight_retained": False,
                "hindsight_document_id": None,
                "is_repeat_incident": is_rep,
                "is_synthetic": True,
                "resolved_at": rep_at + timedelta(hours=4) if st == "Resolved" else None,
                "updated_at": rep_at + timedelta(hours=4),
            }
        )
    return docs


async def seed_demo_data(retain_to_hindsight: bool = True) -> dict:
    """Idempotently seed demo users, 15 equipment, 30 incidents, and Hindsight memories."""
    db = get_database()
    now = datetime.now(timezone.utc)

    # Demo users for each role
    demo_users = [
        ("usr-demo-admin", "Alex Mercer", "admin@frostline.io", "FrostlineAdmin!2026", "Administrator"),
        ("usr-demo-mgr", "Elena Rostova", "manager@frostline.io", "FrostlineMgr!2026", "Maintenance Manager"),
        ("usr-demo-tech", "Marcus Vance", "tech@frostline.io", "FrostlineTech!2026", "Field Technician"),
    ]
    for uid, name, email, pw, role in demo_users:
        await db.users.update_one(
            {"email": email},
            {
                "$setOnInsert": {
                    "user_id": uid,
                    "name": name,
                    "email": email,
                    "password_hash": hash_password(pw),
                    "role": role,
                    "organization_id": DEMO_ORG_ID,
                    "created_at": now,
                }
            },
            upsert=True,
        )

    await db.organizations.update_one(
        {"organization_id": DEMO_ORG_ID},
        {
            "$setOnInsert": {
                "organization_id": DEMO_ORG_ID,
                "name": "Frostline Industrial Demo Plant",
                "created_at": now,
            }
        },
        upsert=True,
    )

    eq_rows = _build_equipment_seed(now)
    for eq in eq_rows:
        await db.equipment.update_one(
            {"organization_id": DEMO_ORG_ID, "equipment_id": eq["equipment_id"]},
            {"$setOnInsert": eq},
            upsert=True,
        )

    inc_rows = _build_incidents_seed(now)
    retained_count = 0
    retain_errors = 0

    for inc in inc_rows:
        await db.incidents.update_one(
            {"organization_id": DEMO_ORG_ID, "incident_id": inc["incident_id"]},
            {"$setOnInsert": inc},
            upsert=True,
        )

    if retain_to_hindsight:
        # Retain historical incidents that have interventions and aren't yet retained
        to_retain = await db.incidents.find(
            {
                "organization_id": DEMO_ORG_ID,
                "is_synthetic": True,
                "intervention_performed": {"$ne": None},
                "hindsight_retained": {"$ne": True},
            }
        ).to_list(length=50)

        for inc in to_retain:
            res = await hindsight_service.retain_incident_memory(
                organization_id=DEMO_ORG_ID,
                equipment_id=inc["equipment_id"],
                incident_id=inc["incident_id"],
                incident_summary=f"Symptoms: {', '.join(inc['reported_symptoms'])}. {inc['description']}",
                investigation=inc.get("investigation_notes") or "",
                intervention=inc["intervention_performed"],
                outcome=inc.get("resolution") or "Recorded",
                outcome_succeeded=inc.get("outcome_succeeded"),
                verification_status=inc.get("verification_status", "Unverified"),
                environmental_conditions=inc.get("environmental_conditions"),
                timestamp=inc["reported_at"],
                triggered_by="demo-seed",
            )
            if res.success:
                retained_count += 1
                await db.incidents.update_one(
                    {"incident_id": inc["incident_id"]},
                    {
                        "$set": {
                            "hindsight_retained": True,
                            "hindsight_document_id": res.document_id,
                        }
                    },
                )
            else:
                retain_errors += 1

    return {
        "organization_id": DEMO_ORG_ID,
        "equipment_seeded": len(eq_rows),
        "incidents_seeded": len(inc_rows),
        "hindsight_memories_retained": retained_count,
        "hindsight_retain_errors": retain_errors,
    }


async def reset_demo_data() -> dict:
    """Safely delete ONLY synthetic demonstration records without touching production data."""
    db = get_database()
    eq_res = await db.equipment.delete_many(
        {"organization_id": DEMO_ORG_ID, "is_synthetic": True}
    )
    inc_res = await db.incidents.delete_many(
        {"organization_id": DEMO_ORG_ID, "is_synthetic": True}
    )
    return {
        "equipment_deleted": eq_res.deleted_count,
        "incidents_deleted": inc_res.deleted_count,
    }
