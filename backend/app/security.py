from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.config import settings

COOKIE_NAME = "rag_access_token"
JWT_ALGORITHM = "HS256"
bearer = HTTPBearer(auto_error=False)


def create_admin_token() -> str:
    payload = {
        "sub": settings.admin_username,
        "role": "admin",
        "exp": datetime.now(timezone.utc) + timedelta(hours=12),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def require_admin(request: Request) -> dict[str, str]:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM])
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session") from exc
    if payload.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return {"username": str(payload["sub"]), "role": "admin"}


def require_service_api_key(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> None:
    if not credentials or credentials.credentials != settings.rag_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid RAG API key")


def require_admin_or_service_api_key(
    request: Request, credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer)
) -> None:
    if credentials and credentials.credentials == settings.rag_api_key:
        return
    require_admin(request)
