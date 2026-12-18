"""Tests for Firebase Admin initialization and ID token verification without ADC."""

from datetime import datetime, timedelta, timezone
import json

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509 import CertificateBuilder, Name, NameAttribute, random_serial_number
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
import firebase_admin
from firebase_admin import auth as fb_auth
import jwt as pyjwt
import pytest

from app.core import firebase_auth
from app.core.config import get_settings


def _reset_firebase_state():
    for app in list(firebase_admin._apps.values()):
        firebase_admin.delete_app(app)
    firebase_auth._firebase_app = None
    firebase_auth._token_verifiers.clear()
    get_settings.cache_clear()


def _generate_rsa_cert_and_key():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = Name([NameAttribute(NameOID.COMMON_NAME, "frostline-test")])
    now = datetime.now(timezone.utc)
    cert = (
        CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(hours=1))
        .sign(private_key, hashes.SHA256())
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode("utf-8")
    return private_key, cert_pem


def test_project_id_only_init_and_reuse(monkeypatch):
    _reset_firebase_state()
    try:
        monkeypatch.setenv("FIREBASE_PROJECT_ID", "frostline-488fc")
        monkeypatch.setenv(
            "FIREBASE_SERVICE_ACCOUNT_PATH",
            r"C:\nonexistent\firebase-service-account.json",
        )
        monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
        get_settings.cache_clear()

        app = firebase_auth.get_firebase_app()
        assert app is not None
        assert app.project_id == "frostline-488fc"

        # Calling again reuses the already initialized app
        reused = firebase_auth.get_firebase_app()
        assert reused is app
    finally:
        _reset_firebase_state()


def test_verify_id_token_without_adc_validates_signature_aud_and_iss(monkeypatch):
    _reset_firebase_state()
    try:
        monkeypatch.setenv("FIREBASE_PROJECT_ID", "frostline-488fc")
        monkeypatch.setenv("FIREBASE_SERVICE_ACCOUNT_PATH", "")
        monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
        get_settings.cache_clear()

        private_key, cert_pem = _generate_rsa_cert_and_key()
        kid = "test-kid-1"

        # Prime the verifier and stub its HTTP cert fetch to return our test x509 cert
        app = firebase_auth.get_firebase_app()
        assert app is not None
        verifier = firebase_auth._get_token_verifier(app)

        class _FakeResponse:
            status = 200
            headers = {}
            data = json.dumps({kid: cert_pem}).encode("utf-8")

        monkeypatch.setattr(verifier, "request", lambda *a, **kw: _FakeResponse())

        now = int(datetime.now(timezone.utc).timestamp())
        valid_token = pyjwt.encode(
            {
                "iss": "https://securetoken.google.com/frostline-488fc",
                "aud": "frostline-488fc",
                "auth_time": now - 10,
                "user_id": "fb-user-123",
                "sub": "fb-user-123",
                "iat": now - 10,
                "exp": now + 3600,
                "email": "tech@frostline.io",
            },
            private_key,
            algorithm="RS256",
            headers={"kid": kid},
        )

        claims = firebase_auth.verify_firebase_id_token(valid_token)
        assert claims["uid"] == "fb-user-123"
        assert claims["sub"] == "fb-user-123"
        assert claims["aud"] == "frostline-488fc"
        assert claims["email"] == "tech@frostline.io"

        # Wrong audience must be rejected
        wrong_aud_token = pyjwt.encode(
            {
                "iss": "https://securetoken.google.com/frostline-488fc",
                "aud": "other-project",
                "sub": "fb-user-123",
                "iat": now - 10,
                "exp": now + 3600,
            },
            private_key,
            algorithm="RS256",
            headers={"kid": kid},
        )
        with pytest.raises(fb_auth.InvalidIdTokenError):
            firebase_auth.verify_firebase_id_token(wrong_aud_token)

        # Wrong issuer must be rejected
        wrong_iss_token = pyjwt.encode(
            {
                "iss": "https://securetoken.google.com/other-project",
                "aud": "frostline-488fc",
                "sub": "fb-user-123",
                "iat": now - 10,
                "exp": now + 3600,
            },
            private_key,
            algorithm="RS256",
            headers={"kid": kid},
        )
        with pytest.raises(fb_auth.InvalidIdTokenError):
            firebase_auth.verify_firebase_id_token(wrong_iss_token)

        # Malformed token must raise InvalidIdTokenError, never DefaultCredentialsError
        with pytest.raises(fb_auth.InvalidIdTokenError):
            firebase_auth.verify_firebase_id_token("not-a-valid-jwt")
    finally:
        _reset_firebase_state()


def test_project_id_mismatch_raises_runtime_error(monkeypatch):
    _reset_firebase_state()
    try:
        firebase_admin.initialize_app(options={"projectId": "wrong-project"})
        monkeypatch.setenv("FIREBASE_PROJECT_ID", "frostline-488fc")
        get_settings.cache_clear()

        with pytest.raises(RuntimeError, match="project ID mismatch"):
            firebase_auth.verify_firebase_id_token("any.token.value")
    finally:
        _reset_firebase_state()


def test_optional_service_account_path_is_preserved(monkeypatch, tmp_path):
    _reset_firebase_state()
    try:
        sa_file = tmp_path / "sa.json"
        sa_file.write_text("{}", encoding="utf-8")

        monkeypatch.setenv("FIREBASE_PROJECT_ID", "frostline-488fc")
        monkeypatch.setenv("FIREBASE_SERVICE_ACCOUNT_PATH", str(sa_file))
        get_settings.cache_clear()

        sentinel_cred = object()
        called = {}

        def _fake_cert(path):
            called["cert_path"] = path
            return sentinel_cred

        def _fake_init(cred=None, options=None):
            called["cred"] = cred
            called["options"] = options

            class _FakeApp:
                name = "[DEFAULT]"
                project_id = "frostline-488fc"

            return _FakeApp()

        monkeypatch.setattr(firebase_auth.credentials, "Certificate", _fake_cert)
        monkeypatch.setattr(firebase_auth.firebase_admin, "initialize_app", _fake_init)

        app = firebase_auth.get_firebase_app()
        assert app is not None
        assert called["cert_path"] == str(sa_file)
        assert called["cred"] is sentinel_cred
        assert called["options"] == {"projectId": "frostline-488fc"}
    finally:
        _reset_firebase_state()
