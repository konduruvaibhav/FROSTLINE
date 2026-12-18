"""Firebase Admin SDK initialization and ID token verification."""

import logging
import os
from typing import Any, Optional

import firebase_admin
from firebase_admin import _token_gen
from firebase_admin import auth as fb_auth
from firebase_admin import credentials
from google.auth.exceptions import DefaultCredentialsError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_firebase_app: Optional[firebase_admin.App] = None
_token_verifiers: dict[str, _token_gen.TokenVerifier] = {}


def get_firebase_app() -> Optional[firebase_admin.App]:
    """Lazily initialize and return the Firebase Admin app if configured."""
    global _firebase_app
    if _firebase_app is not None and _firebase_app.name in firebase_admin._apps:
        return _firebase_app
    _firebase_app = None

    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        return _firebase_app

    settings = get_settings()
    project_id = settings.firebase_project_id.strip()
    sa_path = settings.firebase_service_account_path.strip()

    try:
        if sa_path and os.path.isfile(sa_path):
            cred = credentials.Certificate(sa_path)
            opts = {"projectId": project_id} if project_id else None
            _firebase_app = firebase_admin.initialize_app(cred, options=opts)
            logger.info("Initialized Firebase Admin with service account certificate")
            return _firebase_app

        gac_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
        if gac_path and os.path.isfile(gac_path):
            opts = {"projectId": project_id} if project_id else None
            _firebase_app = firebase_admin.initialize_app(options=opts)
            logger.info("Initialized Firebase Admin with default credentials")
            return _firebase_app

        if project_id:
            _firebase_app = firebase_admin.initialize_app(
                options={"projectId": project_id}
            )
            logger.info(
                "Initialized Firebase Admin for project '%s' (public cert verification)",
                project_id,
            )
            return _firebase_app
    except Exception as exc:
        logger.warning("Firebase Admin initialization failed: %s", type(exc).__name__)
        return None

    return None


def _get_token_verifier(app: firebase_admin.App) -> _token_gen.TokenVerifier:
    """Return a cached TokenVerifier for public-certificate ID token verification."""
    verifier = _token_verifiers.get(app.name)
    if verifier is None or verifier.id_token_verifier.project_id != app.project_id:
        verifier = _token_gen.TokenVerifier(app)
        _token_verifiers[app.name] = verifier
    return verifier


def verify_firebase_id_token(id_token: str) -> dict[str, Any]:
    """Verify a Firebase ID token and return decoded claims."""
    app = get_firebase_app()
    if app is None:
        raise RuntimeError(
            "Firebase Admin is not configured. Set FIREBASE_PROJECT_ID or FIREBASE_SERVICE_ACCOUNT_PATH."
        )

    expected_project_id = get_settings().firebase_project_id.strip()
    if expected_project_id and app.project_id != expected_project_id:
        raise RuntimeError(
            f"Firebase Admin project ID mismatch: expected '{expected_project_id}', got '{app.project_id}'."
        )

    try:
        return fb_auth.verify_id_token(id_token, app=app)
    except DefaultCredentialsError:
        # firebase_admin.auth._get_client() eagerly loads ADC even though ID token
        # verification only needs the project ID and Google's public x509 certs.
        return _get_token_verifier(app).verify_id_token(id_token)
