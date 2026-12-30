import os
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text

from app.database import get_engine

password_hasher = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing. Set a long random secret in .env.")


def hash_password(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password, password_hash)
    except Exception:
        return False


def authenticate_user(employee_id: str, password: str) -> dict[str, Any] | None:
    with get_engine().connect() as conn:
        row = conn.execute(
            text("""
                SELECT TOP (1)
                    user_id, employee_id, full_name, email,
                    password_hash, role, is_active, must_change_password
                FROM dbo.users
                WHERE employee_id = :employee_id
            """),
            {"employee_id": employee_id.strip()},
        ).mappings().first()

    if not row or not row["is_active"]:
        return None
    if not verify_password(password, row["password_hash"]):
        return None

    return {
        "user_id": row["user_id"],
        "employee_id": row["employee_id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "role": row["role"],
        "must_change_password": bool(row["must_change_password"]),
    }


def create_access_token(user: dict[str, Any]) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["user_id"]),
        "employee_id": user["employee_id"],
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired login token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    with get_engine().connect() as conn:
        row = conn.execute(
            text("""
                SELECT user_id, employee_id, full_name, email, role, is_active, must_change_password
                FROM dbo.users
                WHERE user_id = :user_id
            """),
            {"user_id": user_id},
        ).mappings().first()

    if not row or not row["is_active"]:
        raise HTTPException(status_code=401, detail="Account is inactive or unavailable.")

    return dict(row)


def require_roles(*roles: str):
    def dependency(user: dict[str, Any] = Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="You do not have permission for this action.")
        return user
    return dependency


def update_user_password(user_id: int, current_password: str, new_password: str) -> None:
    if len(new_password) < 12:
        raise ValueError("New password must contain at least 12 characters.")
    if current_password == new_password:
        raise ValueError("New password must be different from the current password.")

    with get_engine().begin() as conn:
        row = conn.execute(
            text("SELECT password_hash FROM dbo.users WHERE user_id = :user_id AND is_active = 1"),
            {"user_id": user_id},
        ).mappings().first()
        if not row or not verify_password(current_password, row["password_hash"]):
            raise PermissionError("Current password is incorrect.")
        conn.execute(
            text("UPDATE dbo.users SET password_hash = :password_hash, must_change_password = 0, updated_at = SYSUTCDATETIME() WHERE user_id = :user_id"),
            {"password_hash": hash_password(new_password), "user_id": user_id},
        )
