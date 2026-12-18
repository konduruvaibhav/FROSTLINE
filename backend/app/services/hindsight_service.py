"""Genuine Hindsight persistent memory integration service."""

from datetime import datetime, timezone
import logging
import re
import time
from typing import Optional
import uuid

from hindsight_client import Hindsight

from app.core.config import get_settings
from app.db.mongodb import mongo_manager
from app.models.memory import (
    MemoryAuditRecord,
    MemoryRecallResponse,
    MemoryRetainResponse,
    RecalledMemoryItem,
)

logger = logging.getLogger(__name__)


def _sanitize_bank_id(organization_id: str) -> str:
    """Derive a deterministic, Hindsight-safe bank ID per organization."""
    slug = re.sub(r"[^a-zA-Z0-9_-]", "-", organization_id.strip().lower())
    return f"frostline-{slug}"[:64]


class HindsightService:
    """Manages Hindsight retain, recall, bank isolation, and audit logging."""

    def __init__(self) -> None:
        self._client: Optional[Hindsight] = None
        self._initialized_banks: set[str] = set()

    def _is_cloud_url(self, base_url: str) -> bool:
        return "vectorize.io" in base_url.lower()

    def _get_client(self) -> tuple[Optional[Hindsight], Optional[str]]:
        settings = get_settings()
        base_url = settings.hindsight_base_url.strip()
        api_key = settings.hindsight_api_key.strip()

        if not base_url:
            return None, "HINDSIGHT_BASE_URL is not configured."

        if self._is_cloud_url(base_url) and (
            not api_key or api_key.startswith("your-")
        ):
            return None, "HINDSIGHT_API_KEY is not configured for Hindsight Cloud."

        if self._client is None:
            self._client = Hindsight(
                base_url=base_url,
                api_key=api_key if api_key and not api_key.startswith("your-") else None,
                timeout=30.0,
            )
        return self._client, None

    async def _ensure_bank(self, client: Hindsight, bank_id: str) -> None:
        """Ensure the organization memory bank exists with industrial mission."""
        if bank_id in self._initialized_banks:
            return
        try:
            await client.acreate_bank(
                bank_id=bank_id,
                name=f"FROSTLINE Maintenance Memory ({bank_id})",
                mission=(
                    "Retain verified industrial equipment maintenance incidents, "
                    "investigations, failed and successful repair interventions, "
                    "environmental conditions, and technician verification outcomes."
                ),
            )
            self._initialized_banks.add(bank_id)
        except Exception as exc:
            # Bank may already exist or server may auto-create on retain; log non-fatally
            logger.debug("acreate_bank for %s returned: %s", bank_id, type(exc).__name__)
            self._initialized_banks.add(bank_id)

    async def _log_audit(self, record: MemoryAuditRecord) -> None:
        """Persist memory operation audit record in MongoDB if connected."""
        if mongo_manager.db is None:
            return
        try:
            await mongo_manager.db.memory_audit_logs.insert_one(
                record.model_dump(mode="python")
            )
        except Exception as exc:
            logger.warning("Failed to write memory audit log: %s", exc)

    async def check_status(self) -> dict:
        """Return live Hindsight configuration and reachability status."""
        settings = get_settings()
        client, err = self._get_client()
        if err or client is None:
            return {
                "status": "unconfigured",
                "base_url": settings.hindsight_base_url,
                "detail": err,
            }
        try:
            # Lightweight bank list or health probe via SDK
            await client.arecall(
                bank_id="frostline-health-probe",
                query="health check",
                max_tokens=64,
                budget="low",
            )
            return {
                "status": "healthy",
                "base_url": settings.hindsight_base_url,
                "detail": "Connected to Hindsight API",
            }
        except Exception as exc:
            msg = str(exc)
            if "404" in msg or "NotFound" in type(exc).__name__:
                return {
                    "status": "healthy",
                    "base_url": settings.hindsight_base_url,
                    "detail": "Connected to Hindsight API",
                }
            if "401" in msg or "403" in msg or "Unauthorized" in msg:
                return {
                    "status": "auth_error",
                    "base_url": settings.hindsight_base_url,
                    "detail": "Hindsight authentication failed. Check HINDSIGHT_API_KEY.",
                }
            return {
                "status": "unavailable",
                "base_url": settings.hindsight_base_url,
                "detail": f"Hindsight unreachable ({type(exc).__name__})",
            }

    async def retain_incident_memory(
        self,
        organization_id: str,
        equipment_id: str,
        incident_id: Optional[str],
        incident_summary: str,
        investigation: str,
        intervention: str,
        outcome: str,
        outcome_succeeded: Optional[bool],
        verification_status: str,
        environmental_conditions: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        triggered_by: str = "system",
    ) -> MemoryRetainResponse:
        """Retain a structured maintenance experience into Hindsight."""
        bank_id = _sanitize_bank_id(organization_id)
        client, err = self._get_client()
        ts = timestamp or datetime.now(timezone.utc)
        eq_id = equipment_id.strip().upper()
        doc_id = (
            f"{eq_id}-{incident_id}"
            if incident_id
            else f"{eq_id}-{uuid.uuid4().hex[:8]}"
        )

        if err or client is None:
            await self._log_audit(
                MemoryAuditRecord(
                    audit_id=f"MEM-{uuid.uuid4().hex[:10].upper()}",
                    organization_id=organization_id,
                    bank_id=bank_id,
                    operation="retain",
                    equipment_id=eq_id,
                    incident_id=incident_id,
                    query_or_summary=f"{eq_id}: {intervention}",
                    success=False,
                    error=err,
                    triggered_by=triggered_by,
                    timestamp=datetime.now(timezone.utc),
                )
            )
            return MemoryRetainResponse(success=False, bank_id=bank_id, error=err)

        outcome_label = (
            "RESOLVED / EFFECTIVE"
            if outcome_succeeded is True
            else "FAILED / RECURRED"
            if outcome_succeeded is False
            else "UNVERIFIED"
        )
        formatted_content = (
            f"Equipment ID: {eq_id}\n"
            f"Incident ID: {incident_id or 'N/A'}\n"
            f"Incident: {incident_summary}\n"
            f"Environmental Conditions: {environmental_conditions or 'Not recorded'}\n"
            f"Investigation: {investigation or 'Not recorded'}\n"
            f"Intervention: {intervention}\n"
            f"Outcome ({outcome_label}): {outcome}\n"
            f"Verification Status: {verification_status}\n"
            f"Timestamp: {ts.isoformat()}"
        )

        tags = [f"equipment:{eq_id}", f"org:{organization_id}"]
        if outcome_succeeded is True:
            tags.append("outcome:success")
        elif outcome_succeeded is False:
            tags.append("outcome:failed")
        else:
            tags.append("outcome:unverified")

        start = time.perf_counter()
        try:
            await self._ensure_bank(client, bank_id)
            resp = await client.aretain(
                bank_id=bank_id,
                content=formatted_content,
                timestamp=ts,
                context=f"Industrial maintenance record for {eq_id}",
                document_id=doc_id,
                metadata={
                    "equipment_id": eq_id,
                    "incident_id": incident_id or "",
                    "verification_status": verification_status,
                    "outcome_succeeded": str(outcome_succeeded),
                    "organization_id": organization_id,
                },
                entities=[{"text": eq_id, "type": "Equipment"}],
                tags=tags,
            )
            latency_ms = int((time.perf_counter() - start) * 1000)
            await self._log_audit(
                MemoryAuditRecord(
                    audit_id=f"MEM-{uuid.uuid4().hex[:10].upper()}",
                    organization_id=organization_id,
                    bank_id=bank_id,
                    operation="retain",
                    equipment_id=eq_id,
                    incident_id=incident_id,
                    query_or_summary=f"{eq_id} ({outcome_label}): {intervention}",
                    success=bool(resp.success),
                    result_count=resp.items_count,
                    results_preview=[formatted_content[:240]],
                    latency_ms=latency_ms,
                    triggered_by=triggered_by,
                    timestamp=datetime.now(timezone.utc),
                )
            )
            return MemoryRetainResponse(
                success=bool(resp.success),
                bank_id=resp.bank_id,
                document_id=doc_id,
                operation_id=resp.operation_id,
                latency_ms=latency_ms,
            )
        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            error_msg = f"Hindsight retain failed: {type(exc).__name__}: {exc}"
            logger.error(error_msg)
            await self._log_audit(
                MemoryAuditRecord(
                    audit_id=f"MEM-{uuid.uuid4().hex[:10].upper()}",
                    organization_id=organization_id,
                    bank_id=bank_id,
                    operation="retain",
                    equipment_id=eq_id,
                    incident_id=incident_id,
                    query_or_summary=f"{eq_id}: {intervention}",
                    success=False,
                    error=error_msg,
                    latency_ms=latency_ms,
                    triggered_by=triggered_by,
                    timestamp=datetime.now(timezone.utc),
                )
            )
            return MemoryRetainResponse(
                success=False,
                bank_id=bank_id,
                error=error_msg,
                latency_ms=latency_ms,
            )

    async def recall_memories(
        self,
        organization_id: str,
        query: str,
        equipment_id: Optional[str] = None,
        limit: int = 10,
        triggered_by: str = "system",
    ) -> MemoryRecallResponse:
        """Recall relevant maintenance memories from Hindsight."""
        bank_id = _sanitize_bank_id(organization_id)
        client, err = self._get_client()
        eq_id = equipment_id.strip().upper() if equipment_id else None

        if err or client is None:
            await self._log_audit(
                MemoryAuditRecord(
                    audit_id=f"MEM-{uuid.uuid4().hex[:10].upper()}",
                    organization_id=organization_id,
                    bank_id=bank_id,
                    operation="recall",
                    equipment_id=eq_id,
                    query_or_summary=query,
                    success=False,
                    error=err,
                    triggered_by=triggered_by,
                    timestamp=datetime.now(timezone.utc),
                )
            )
            return MemoryRecallResponse(
                success=False, bank_id=bank_id, query=query, error=err
            )

        start = time.perf_counter()
        try:
            tags = [f"equipment:{eq_id}"] if eq_id else None
            recall_resp = await client.arecall(
                bank_id=bank_id,
                query=query,
                budget="mid",
                max_tokens=4096,
                include_entities=True,
                tags=tags,
                tags_match="any",
            )
            latency_ms = int((time.perf_counter() - start) * 1000)

            items: list[RecalledMemoryItem] = []
            for r in (recall_resp.results or [])[:limit]:
                meta = dict(r.metadata or {})
                if r.scores is not None:
                    meta["scores"] = r.scores.to_dict()
                if r.tags:
                    meta["tags"] = r.tags
                items.append(
                    RecalledMemoryItem(
                        memory_id=r.id,
                        text=r.text,
                        memory_type=r.type,
                        context=r.context,
                        occurred_start=r.occurred_start,
                        occurred_end=r.occurred_end,
                        mentioned_at=r.mentioned_at,
                        document_id=r.document_id,
                        metadata=meta,
                    )
                )

            await self._log_audit(
                MemoryAuditRecord(
                    audit_id=f"MEM-{uuid.uuid4().hex[:10].upper()}",
                    organization_id=organization_id,
                    bank_id=bank_id,
                    operation="recall",
                    equipment_id=eq_id,
                    query_or_summary=query,
                    success=True,
                    result_count=len(items),
                    results_preview=[m.text[:200] for m in items[:4]],
                    latency_ms=latency_ms,
                    triggered_by=triggered_by,
                    timestamp=datetime.now(timezone.utc),
                )
            )
            return MemoryRecallResponse(
                success=True,
                bank_id=bank_id,
                query=query,
                results=items,
                latency_ms=latency_ms,
            )
        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            error_msg = f"Hindsight recall failed: {type(exc).__name__}: {exc}"
            logger.error(error_msg)
            await self._log_audit(
                MemoryAuditRecord(
                    audit_id=f"MEM-{uuid.uuid4().hex[:10].upper()}",
                    organization_id=organization_id,
                    bank_id=bank_id,
                    operation="recall",
                    equipment_id=eq_id,
                    query_or_summary=query,
                    success=False,
                    error=error_msg,
                    latency_ms=latency_ms,
                    triggered_by=triggered_by,
                    timestamp=datetime.now(timezone.utc),
                )
            )
            return MemoryRecallResponse(
                success=False,
                bank_id=bank_id,
                query=query,
                error=error_msg,
                latency_ms=latency_ms,
            )


hindsight_service = HindsightService()
