"""Email + password authentication with HTTP-only JWT cookies."""

from __future__ import annotations

import os
import re
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Cookie, Depends, Header, HTTPException, Response
from sqlalchemy.orm import Session

from deezy.copilot.db import get_session
from deezy.copilot.models import User

COOKIE_NAME = "deezy_token"
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_DEV_SECRET = "dev-insecure-change-me"


def auth_secret() -> str:
    secret = (os.environ.get("DEEZY_AUTH_SECRET") or os.environ.get("AUTH_SECRET") or "").strip()
    if secret:
        return secret
    if os.environ.get("VERCEL"):
        return ""
    return _DEV_SECRET


def auth_configured() -> bool:
    return bool(auth_secret())


def normalize_email(email: str) -> str:
    return email.strip().lower()


def valid_email(email: str) -> bool:
    return bool(EMAIL_RE.match(email)) and len(email) <= 255


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")[:72]
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode("ascii"))
    except ValueError:
        return False


def issue_token(user_id: str, email: str) -> str:
    secret = auth_secret()
    if not secret:
        raise HTTPException(503, "Authentication is not configured (missing DEEZY_AUTH_SECRET).")
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=7)).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_token(token: str) -> dict:
    secret = auth_secret()
    if not secret:
        raise HTTPException(503, "Authentication is not configured (missing DEEZY_AUTH_SECRET).")
    try:
        return jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Your session expired. Please sign in again.") from None
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Please sign in.") from None


def set_session_cookie(response: Response, token: str) -> None:
    secure = bool(os.environ.get("VERCEL")) or os.environ.get("DEEZY_COOKIE_SECURE", "").lower() in (
        "1",
        "true",
        "yes",
    )
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        secure=secure,
        max_age=7 * 24 * 3600,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")


def _token_from_request(
    authorization: str | None,
    cookie: str | None,
) -> str:
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        if token:
            return token
    if cookie:
        return cookie
    raise HTTPException(401, "Please sign in.")


def get_current_user(
    authorization: str | None = Header(default=None),
    deezy_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    session: Session = Depends(get_session),
) -> User:
    token = _token_from_request(authorization, deezy_token)
    payload = decode_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(401, "Please sign in.")
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(401, "Please sign in.")
    return user
