"""System health and service status endpoint."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.db.mongodb import mongo_manager
from app.services.hindsight_service import hindsight_service

router = APIRouter(prefix="/api/health", tags=["Health"])


@router.get("")
async def health_check() -> dict:
    """Report real connectivity and configuration status for Backend, MongoDB, Groq, and Hindsight."""
    settings = get_settings()

    mongo_ok = False
    mongo_detail = "Not connected"
    if mongo_manager.client is not None:
        try:
            await mongo_manager.client.admin.command("ping")
            mongo_ok = True
            mongo_detail = "Connected"
        except Exception as exc:
            mongo_detail = f"Connection error: {type(exc).__name__}"

    groq_configured = bool(
        settings.groq_api_key and not settings.groq_api_key.startswith("your-")
    )
    hindsight_status = await hindsight_service.check_status()

    return {
        "backend": {"status": "healthy", "environment": settings.app_env},
        "mongodb": {"status": "healthy" if mongo_ok else "unavailable", "detail": mongo_detail},
        "groq": {
            "status": "configured" if groq_configured else "unconfigured",
            "model": settings.groq_model,
        },
        "hindsight": hindsight_status,
    }
