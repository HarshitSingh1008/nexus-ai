"""
nexus_cloud_backend/core/security.py

Ed25519 signing for license tokens, JWT auth helpers, and scrypt password hashing.
"""

import base64
import hashlib
import hmac
import json
import os
from typing import Any, Dict

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

try:
    import jwt
except ImportError:
    from jose import jwt  # type: ignore[no-redef]

from nexus_cloud_backend.core.config import get_settings


def get_signing_key() -> Ed25519PrivateKey:
    """Load the Ed25519 private key from settings. Fail closed if unset or invalid."""
    settings = get_settings()
    raw_b64 = (settings.LICENSE_SIGNING_PRIVATE_KEY or "").strip()
    if not raw_b64:
        raise RuntimeError("LICENSE_SIGNING_PRIVATE_KEY is not configured")
    try:
        key_bytes = base64.b64decode(raw_b64, validate=True)
        return Ed25519PrivateKey.from_private_bytes(key_bytes)
    except Exception as exc:
        raise RuntimeError(f"Invalid LICENSE_SIGNING_PRIVATE_KEY: {exc}") from exc


def sign_license_payload(payload: dict) -> str:
    """Sign a license payload with the Ed25519 private key.

    Args:
        payload: Dict with fields: user_id, org_id, tier, seats, features,
                issued_at, expires_at. Must match the canonical ordering
                expected by the client's _canonical_payload().

    Returns:
        Base64-encoded Ed25519 signature.
    """
    canonical = {
        "user_id": payload["user_id"],
        "org_id": payload.get("org_id"),
        "tier": payload["tier"],
        "seats": payload.get("seats", 1),
        "features": sorted(payload.get("features", [])),
        "issued_at": payload["issued_at"],
        "expires_at": payload["expires_at"],
    }
    data = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")

    private_key = get_signing_key()
    signature = private_key.sign(data)
    return base64.b64encode(signature).decode("utf-8")


def hash_password(password: str) -> str:
    """Hash a plaintext password using scrypt with a random 16-byte salt."""
    if not password:
        raise ValueError("Password cannot be empty")
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${base64.b64encode(salt).decode('ascii')}${base64.b64encode(digest).decode('ascii')}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored scrypt hash in constant time."""
    if not password or not stored_hash or not stored_hash.startswith("scrypt$"):
        return False
    try:
        _, salt_b64, digest_b64 = stored_hash.split("$", 2)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def verify_jwt_token(token: str) -> Dict[str, Any]:
    """Decode and verify a JWT access token; raises ValueError/jwt.PyJWTError on failure."""
    settings = get_settings()
    secret = (settings.SECRET_KEY or "").strip()
    if not secret:
        raise RuntimeError("SECRET_KEY is not configured")
    return jwt.decode(token, secret, algorithms=[settings.JWT_ALGORITHM])
