"""FastAPI application entrypoint for FROSTLINE."""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.core.deps import require_roles
from app.core.logging import configure_logging
from app.core.rate_limit import limiter
from app.db.mongodb import close_mongo_connection, connect_to_mongo
from app.db.seed import reset_demo_data, seed_demo_data
from app.models.auth import UserPublic, UserRole
from app.routers import agent, analytics, auth, equipment, health, incidents, memory

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage MongoDB lifecycle on startup and shutdown."""
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title="FROSTLINE API",
    description="Persistent Memory Intelligence for Industrial Field Service",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(equipment.router)
app.include_router(incidents.router)
app.include_router(memory.router)
app.include_router(agent.router)
app.include_router(analytics.router)


@app.post("/api/demo/seed", tags=["Demo"])
async def trigger_demo_seed(
    retain_to_hindsight: bool = True,
    _: UserPublic = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> dict:
    """Idempotently populate synthetic demonstration data and Hindsight memories."""
    return await seed_demo_data(retain_to_hindsight=retain_to_hindsight)


@app.post("/api/demo/reset", tags=["Demo"])
async def trigger_demo_reset(
    _: UserPublic = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> dict:
    """Safely remove only synthetic demonstration records."""
    return await reset_demo_data()
