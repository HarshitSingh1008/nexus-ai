"""Security regression tests for quarantined Cloud SaaS auth & webhooks."""

import hashlib
import hmac
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException


@pytest.mark.asyncio
async def test_auth_login_rejects_wrong_password():
    from nexus_cloud_backend.auth.models import LoginRequest
    from nexus_cloud_backend.auth.routes import login
    from nexus_cloud_backend.core.security import hash_password

    user = SimpleNamespace(
        id="u1",
        email="alice@example.com",
        password_hash=hash_password("CorrectHorseBatteryStaple"),
        is_active=True,
    )
    mock_res = AsyncMock()
    mock_res.scalar_one_or_none = MagicMock(return_value=user)
    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_res)

    ok = await login(LoginRequest(email="alice@example.com", password="CorrectHorseBatteryStaple"), db=mock_db)
    assert ok.user_id == "u1"
    assert ok.access_token

    with pytest.raises(HTTPException) as exc:
        await login(LoginRequest(email="alice@example.com", password="wrong_password"), db=mock_db)
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_auth_me_requires_valid_bearer_token():
    from nexus_cloud_backend.auth.routes import get_profile

    mock_db = AsyncMock()
    with pytest.raises(HTTPException) as exc1:
        await get_profile(authorization=None, db=mock_db)
    assert exc1.value.status_code == 401

    with pytest.raises(HTTPException) as exc2:
        await get_profile(authorization="Bearer invalid.jwt.token", db=mock_db)
    assert exc2.value.status_code == 401


@pytest.mark.asyncio
async def test_auth_oauth_google_fails_closed_when_unconfigured():
    from nexus_cloud_backend.auth.routes import oauth_google

    mock_db = AsyncMock()
    with pytest.raises(HTTPException) as exc:
        await oauth_google(code="arbitrary_code", db=mock_db)
    assert exc.value.status_code == 501


@pytest.mark.asyncio
async def test_paddle_webhook_requires_paddle_secret_not_stripe(monkeypatch):
    from nexus_cloud_backend.billing.paddle_webhooks import handle_paddle_webhook
    from nexus_cloud_backend.core.config import get_settings

    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "stripe_only_secret")
    monkeypatch.delenv("PADDLE_WEBHOOK_SECRET", raising=False)
    get_settings.cache_clear()

    payload = json.dumps({"event_id": "evt_1", "event_type": "transaction.completed", "data": {}}).encode()
    sig_with_stripe = hmac.new(b"stripe_only_secret", payload, hashlib.sha256).hexdigest()

    req = MagicMock()
    req.body = AsyncMock(return_value=payload)
    req.headers = {"paddle-signature": sig_with_stripe}
    mock_db = AsyncMock()

    with pytest.raises(HTTPException) as exc:
        await handle_paddle_webhook(req, db=mock_db)
    assert exc.value.status_code == 503
