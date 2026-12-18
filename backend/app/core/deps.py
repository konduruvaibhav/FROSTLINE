"""FastAPI dependencies for authentication and role-based access control."""

from datetime import datetime, timezone
from typing import Any, Callable
import uuid

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from app.core.firebase_auth import verify_firebase_id_token
from app.core.security import decode_access_token, sanitize_text
from app.db.mongodb import get_database
from app.models.auth import UserPublic, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


async def _resolve_firebase_user(claims: dict[str, Any]) -> UserPublic:
    """Resolve or provision a MongoDB user profile for a verified Firebase token."""
    db = get_database()
    uid = str(claims.get("uid") or claims.get("sub") or "").strip()
    email = str(claims.get("email") or "").strip().lower()
    if not uid or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Firebase token missing required uid or email claim.",
        )

    user_doc = await db.users.find_one(
        {"$or": [{"firebase_uid": uid}, {"email": email}]}
    )
    now = datetime.now(timezone.utc)

    if user_doc:
        if user_doc.get("firebase_uid") != uid:
            await db.users.update_one(
                {"user_id": user_doc["user_id"]},
                {"$set": {"firebase_uid": uid}},
            )
        return UserPublic(
            user_id=user_doc["user_id"],
            name=user_doc["name"],
            email=user_doc["email"],
            role=UserRole(user_doc["role"]),
            organization_id=user_doc["organization_id"],
            created_at=user_doc["created_at"],
        )

    # Auto-provision first-time Firebase / Google Sign-In user
    display_name = sanitize_text(
        str(claims.get("name") or email.split("@")[0]), max_length=100
    )
    user_id = f"usr-{uuid.uuid4().hex[:12]}"
    org_id = "org-frostline-demo"
    new_doc = {
        "user_id": user_id,
        "firebase_uid": uid,
        "name": display_name,
        "email": email,
        "password_hash": "",
        "role": UserRole.TECHNICIAN.value,
        "organization_id": org_id,
        "auth_provider": "firebase",
        "created_at": now,
    }
    await db.users.insert_one(new_doc)
    await db.organizations.update_one(
        {"organization_id": org_id},
        {
            "$setOnInsert": {
                "organization_id": org_id,
                "name": "Frostline Industrial Demo Plant",
                "created_at": now,
            }
        },
        upsert=True,
    )
    return UserPublic(
        user_id=user_id,
        name=display_name,
        email=email,
        role=UserRole.TECHNICIAN,
        organization_id=org_id,
        created_at=now,
    )


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> UserPublic:
    """Authenticate caller via Firebase ID token or backend JWT."""
    token = None
    if credentials is not None and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    elif "frostline_token" in request.cookies:
        token = request.cookies.get("frostline_token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # 1. Try backend HS256 JWT
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if user_id:
            db = get_database()
            user_doc = await db.users.find_one({"user_id": user_id})
            if user_doc:
                return UserPublic(
                    user_id=user_doc["user_id"],
                    name=user_doc["name"],
                    email=user_doc["email"],
                    role=UserRole(user_doc["role"]),
                    organization_id=user_doc["organization_id"],
                    created_at=user_doc["created_at"],
                )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        ) from exc
    except jwt.InvalidTokenError:
        pass

    # 2. Try Firebase ID token (RS256 verified by Firebase Admin SDK)
    try:
        claims = verify_firebase_id_token(token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {type(exc).__name__}",
        ) from exc

    return await _resolve_firebase_user(claims)


def require_roles(*allowed_roles: UserRole) -> Callable[..., UserPublic]:
    """Dependency factory enforcing that the authenticated user has an allowed role."""

    async def _role_checker(
        current_user: UserPublic = Depends(get_current_user),
    ) -> UserPublic:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this action.",
            )
        return current_user

    return _role_checker
