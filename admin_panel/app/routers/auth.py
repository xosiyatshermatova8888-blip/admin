import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.config import settings
from app.database import get_db
from app.deps import get_current_admin
from app.schemas import LoginRequest
from app.security import COOKIE_NAME, create_access_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

FAILED_ATTEMPTS: dict[str, tuple[int, float]] = {}
MAX_ATTEMPTS = 5
LOCK_SECONDS = 300


def _check_lock(ip: str) -> None:
    attempts, locked_until = FAILED_ATTEMPTS.get(ip, (0, 0.0))
    if attempts >= MAX_ATTEMPTS and time.time() < locked_until:
        remaining = int(locked_until - time.time())
        raise HTTPException(status_code=429, detail=f"Juda ko‘p urinishlar. {remaining} soniyadan keyin qayta urining.")


def _register_failure(ip: str) -> None:
    attempts, locked_until = FAILED_ATTEMPTS.get(ip, (0, 0.0))
    attempts += 1
    FAILED_ATTEMPTS[ip] = (attempts, time.time() + LOCK_SECONDS if attempts >= MAX_ATTEMPTS else locked_until)


def _reset_failures(ip: str) -> None:
    FAILED_ATTEMPTS.pop(ip, None)


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    _check_lock(ip)

    admin = db.scalar(select(models.Admin).where(models.Admin.username == payload.username))
    if admin is None or not verify_password(payload.password, admin.password_hash):
        _register_failure(ip)
        raise HTTPException(status_code=401, detail="Login yoki parol noto‘g‘ri")

    _reset_failures(ip)
    token = create_access_token(admin.id)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="strict",
        max_age=86400 * 7,
        secure=settings.cookie_secure,
    )
    return {"ok": True, "admin": {"id": admin.id, "username": admin.username, "full_name": admin.full_name}}


@router.post("/logout", response_model=None)
def logout(_admin: models.Admin = Depends(get_current_admin), response: Response = Response()):
    response.delete_cookie(COOKIE_NAME)
    return {"ok": True}


@router.get("/logout-page")
def logout_page():
    resp = RedirectResponse(url="/login", status_code=303)
    resp.delete_cookie(COOKIE_NAME)
    return resp


@router.get("/me")
def me(admin: models.Admin = Depends(get_current_admin)):
    return {"id": admin.id, "username": admin.username, "full_name": admin.full_name, "is_superuser": admin.is_superuser}