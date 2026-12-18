"""Authentication API routes."""

from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.deps import bearer_scheme, get_current_user
from app.core.firebase_auth import verify_firebase_id_token
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    hash_password,
    sanitize_text,
    verify_password,
)
from app.db.mongodb import get_database
from app.models.auth import (
    TokenResponse,
    UserLoginRequest,
    UserPublic,
    UserRegisterRequest,
    UserRole,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
async def register(
    request: Request,
    response: Response,
    payload: UserRegisterRequest,
) -> TokenResponse:
    """Register a new user and issue an HttpOnly session cookie + JWT."""
    db = get_database()
    email = payload.email.lower().strip()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user_id = f"usr-{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc)
    org_id = sanitize_text(payload.organization_id, max_length=64)
    name = sanitize_text(payload.name, max_length=100)

    user_doc = {
        "user_id": user_id,
        "name": name,
        "email": email,
        "password_hash": hash_password(payload.password),
        "role": payload.role.value,
        "organization_id": org_id,
        "created_at": now,
    }
    await db.users.insert_one(user_doc)

    # Ensure organization record exists
    await db.organizations.update_one(
        {"organization_id": org_id},
        {
            "$setOnInsert": {
                "organization_id": org_id,
                "name": sanitize_text(
                    payload.organization_name or org_id, max_length=120
                ),
                "created_at": now,
            }
        },
        upsert=True,
    )

    settings = get_settings()
    token = create_access_token(
        subject=user_id,
        role=payload.role.value,
        organization_id=org_id,
        email=email,
        name=name,
    )
    response.set_cookie(
        key="frostline_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        max_age=settings.jwt_expire_minutes * 60,
    )

    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.jwt_expire_minutes,
        user=UserPublic(
            user_id=user_id,
            name=name,
            email=email,
            role=payload.role,
            organization_id=org_id,
            created_at=now,
        ),
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("15/minute")
async def login(
    request: Request,
    response: Response,
    payload: UserLoginRequest,
) -> TokenResponse:
    """Authenticate user credentials and set HttpOnly JWT cookie."""
    db = get_database()
    email = payload.email.lower().strip()
    user_doc = await db.users.find_one({"email": email})
    if not user_doc or not verify_password(payload.password, user_doc["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    settings = get_settings()
    token = create_access_token(
        subject=user_doc["user_id"],
        role=user_doc["role"],
        organization_id=user_doc["organization_id"],
        email=user_doc["email"],
        name=user_doc["name"],
    )
    response.set_cookie(
        key="frostline_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        max_age=settings.jwt_expire_minutes * 60,
    )

    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.jwt_expire_minutes,
        user=UserPublic(
            user_id=user_doc["user_id"],
            name=user_doc["name"],
            email=user_doc["email"],
            role=UserRole(user_doc["role"]),
            organization_id=user_doc["organization_id"],
            created_at=user_doc["created_at"],
        ),
    )


@router.post("/logout")
async def logout(response: Response) -> dict[str, str]:
    """Clear the authentication session cookie."""
    response.delete_cookie(key="frostline_token", samesite="lax")
    return {"status": "logged_out"}


@router.get("/me", response_model=UserPublic)
async def me(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    """Return the currently authenticated user's profile."""
    return current_user


class FirebaseSyncRequest(BaseModel):
    """Profile metadata submitted after Firebase registration or Google sign-in."""

    name: str | None = Field(default=None, min_length=2, max_length=100)
    role: UserRole = UserRole.TECHNICIAN
    organization_id: str = Field(
        default="org-frostline-demo", min_length=3, max_length=64
    )


@router.post("/firebase/sync", response_model=UserPublic)
async def sync_firebase_profile(
    payload: FirebaseSyncRequest,
    credentials=Depends(bearer_scheme),
) -> UserPublic:
    """Verify Firebase ID token and create/sync the user's FROSTLINE profile in MongoDB."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Firebase Bearer ID token required.",
        )
    try:
        claims = verify_firebase_id_token(credentials.credentials)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid Firebase ID token: {type(exc).__name__}",
        ) from exc

    db = get_database()
    uid = str(claims.get("uid") or claims.get("sub") or "").strip()
    email = str(claims.get("email") or "").strip().lower()
    if not uid or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Firebase token missing uid or email.",
        )

    now = datetime.now(timezone.utc)
    org_id = sanitize_text(payload.organization_id, max_length=64)
    display_name = sanitize_text(
        payload.name or str(claims.get("name") or email.split("@")[0]),
        max_length=100,
    )

    existing = await db.users.find_one(
        {"$or": [{"firebase_uid": uid}, {"email": email}]}
    )
    if existing:
        await db.users.update_one(
            {"user_id": existing["user_id"]},
            {"$set": {"firebase_uid": uid}},
        )
        return UserPublic(
            user_id=existing["user_id"],
            name=existing["name"],
            email=existing["email"],
            role=UserRole(existing["role"]),
            organization_id=existing["organization_id"],
            created_at=existing["created_at"],
        )

    user_id = f"usr-{uuid.uuid4().hex[:12]}"
    user_doc = {
        "user_id": user_id,
        "firebase_uid": uid,
        "name": display_name,
        "email": email,
        "password_hash": "",
        "role": payload.role.value,
        "organization_id": org_id,
        "auth_provider": "firebase",
        "created_at": now,
    }
    await db.users.insert_one(user_doc)
    await db.organizations.update_one(
        {"organization_id": org_id},
        {
            "$setOnInsert": {
                "organization_id": org_id,
                "name": org_id,
                "created_at": now,
            }
        },
        upsert=True,
    )
    return UserPublic(
        user_id=user_id,
        name=display_name,
        email=email,
        role=payload.role,
        organization_id=org_id,
        created_at=now,
    )
