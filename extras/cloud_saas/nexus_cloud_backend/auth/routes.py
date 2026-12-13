"""
nexus_cloud_backend/auth/routes.py

Authentication endpoints: signup, login, OAuth2 callback, profile.
Enforces password hashing, DB user lookup, and JWT verification (fail-closed).
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, status

try:
    import jwt
except ImportError:
    from jose import jwt  # type: ignore[no-redef]
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus_cloud_backend.auth.models import (
    AuthResponse,
    LoginRequest,
    SignupRequest,
    UserProfileResponse,
)
from nexus_cloud_backend.core.config import get_settings
from nexus_cloud_backend.core.security import hash_password, verify_jwt_token, verify_password
from nexus_cloud_backend.db.models import Subscription, User
from nexus_cloud_backend.db.session import get_async_db

router = APIRouter(prefix="/auth", tags=["auth"])


def _create_jwt(user_id: str, email: str) -> str:
    """Create a JWT access token."""
    settings = get_settings()
    secret = (settings.SECRET_KEY or "").strip()
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Auth signing secret is not configured",
        )
    payload = {
        "sub": user_id,
        "email": email,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRY_HOURS),
    }
    return jwt.encode(payload, secret, algorithm=settings.JWT_ALGORITHM)


@router.post("/signup", response_model=AuthResponse)
async def signup(
    request: SignupRequest,
    db: AsyncSession = Depends(get_async_db),
):
    """Create a new user account with salted scrypt password hash."""
    if not request.password or len(request.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters.",
        )

    existing = await db.execute(select(User).where(User.email == request.email))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user_id = str(uuid.uuid4())
    user = User(
        id=user_id,
        email=request.email,
        password_hash=hash_password(request.password),
    )
    db.add(user)
    await db.commit()

    token = _create_jwt(user_id, request.email)
    return AuthResponse(access_token=token, user_id=user_id, email=request.email)


@router.post("/login", response_model=AuthResponse)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_async_db),
):
    """Authenticate a user with email and password against stored hash."""
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()
    if (
        user is None
        or not user.is_active
        or not user.password_hash
        or not verify_password(request.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = _create_jwt(user.id, user.email)
    return AuthResponse(access_token=token, user_id=user.id, email=user.email)


@router.get("/me", response_model=UserProfileResponse)
async def get_profile(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_async_db),
):
    """Get the authenticated user's profile from a verified Bearer JWT."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token.",
        )
    raw_token = authorization[len("Bearer "):].strip()
    try:
        claims = verify_jwt_token(raw_token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {exc}",
        ) from exc

    user_id = claims.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token claims.")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    sub_result = await db.execute(
        select(Subscription)
        .where(Subscription.user_id == user.id)
        .where(Subscription.status.in_(["active", "trialing"]))
        .order_by(Subscription.current_period_end.desc())
        .limit(1)
    )
    sub = sub_result.scalar_one_or_none()
    tier = sub.tier.value if sub and hasattr(sub.tier, "value") else "free"

    return UserProfileResponse(
        id=user.id,
        email=user.email,
        tier=tier,
        org_id=user.org_id,
        telemetry_consent=bool(user.telemetry_consent),
        created_at=user.created_at or datetime.now(timezone.utc),
    )


@router.post("/oauth/google", response_model=AuthResponse)
async def oauth_google(
    code: str,
    redirect_uri: str = "https://nexus-ai.dev/auth/callback",
    db: AsyncSession = Depends(get_async_db),
):
    """Exchange a Google OAuth2 authorization code and authenticate the verified user."""
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google OAuth is not configured on this server.",
        )
    if not code or not code.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing OAuth code.")

    async with httpx.AsyncClient(timeout=10.0) as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code.strip(),
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if token_resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google OAuth code exchange failed.",
            )
        id_token = token_resp.json().get("id_token")
        if not id_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google OAuth response missing id_token.",
            )
        info_resp = await client.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": id_token},
        )
        if info_resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google ID token verification failed.",
            )
        info = info_resp.json()

    if info.get("aud") != settings.GOOGLE_CLIENT_ID or not info.get("email_verified"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google token audience.")

    email = str(info["email"])
    oauth_sub = str(info.get("sub", ""))
    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if user is None:
        user = User(
            id=str(uuid.uuid4()),
            email=email,
            oauth_provider="google",
            oauth_id=oauth_sub,
        )
        db.add(user)
        await db.commit()

    token = _create_jwt(user.id, user.email)
    return AuthResponse(access_token=token, user_id=user.id, email=user.email)
