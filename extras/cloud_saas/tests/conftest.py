"""Shared fixtures for optional Cloud SaaS tests."""

import base64
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

CLOUD_SAAS_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = CLOUD_SAAS_ROOT.parent.parent
for p in (str(REPO_ROOT), str(CLOUD_SAAS_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)


@pytest.fixture(autouse=True)
def _ephemeral_cloud_secrets(monkeypatch):
    """Provide ephemeral per-test signing keys (never hardcoded) and clear cached CloudSettings."""
    priv = Ed25519PrivateKey.generate()
    priv_raw = priv.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_raw = priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    priv_b64 = base64.b64encode(priv_raw).decode("ascii")
    pub_b64 = base64.b64encode(pub_raw).decode("ascii")

    monkeypatch.setenv("LICENSE_SIGNING_PRIVATE_KEY", priv_b64)
    monkeypatch.setenv("SECRET_KEY", "test-ephemeral-jwt-secret-key-0123456789")
    monkeypatch.setenv("PADDLE_WEBHOOK_SECRET", "test-paddle-webhook-secret")

    import nexus_billing.license_manager as lm_mod
    from nexus_cloud_backend.core.config import get_settings

    monkeypatch.setattr(lm_mod, "NEXUS_LICENSE_PUBLIC_KEY_B64", pub_b64)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
