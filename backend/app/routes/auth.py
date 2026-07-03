from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from app.config import settings
from app.schemas import AuthUser, LoginRequest
from app.security import COOKIE_NAME, create_admin_token, require_admin

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AuthUser)
def login(payload: LoginRequest, response: Response) -> AuthUser:
    if payload.username != settings.admin_username or payload.password != settings.admin_password:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    response.set_cookie(COOKIE_NAME, create_admin_token(), httponly=True, samesite="lax")
    return AuthUser(username=settings.admin_username)


@router.get("/me", response_model=AuthUser)
def me(user: dict[str, str] = Depends(require_admin)) -> AuthUser:
    return AuthUser(username=user["username"])


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    response.delete_cookie(COOKIE_NAME)
    return {"status": "ok"}
