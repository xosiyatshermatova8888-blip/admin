from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.deps import get_current_admin
from app.schemas import GymSettingsUpdate, PasswordChangeRequest
from app.security import hash_password, verify_password

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _get_setting(db: Session, key: str) -> str:
    row = db.get(models.SystemSetting, key)
    return row.value if row else ""


@router.get("")
def get_settings(db: Session = Depends(get_db), admin: models.Admin = Depends(get_current_admin)):
    return {"gym_name": _get_setting(db, "gym_name"), "admin": {"username": admin.username, "full_name": admin.full_name}}


@router.put("")
def update_settings(
    payload: GymSettingsUpdate,
    db: Session = Depends(get_db),
    _admin: models.Admin = Depends(get_current_admin),
):
    row = db.get(models.SystemSetting, "gym_name")
    if row:
        row.value = payload.gym_name
    else:
        db.add(models.SystemSetting(key="gym_name", value=payload.gym_name))
    db.commit()
    return {"gym_name": payload.gym_name}


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_db),
    admin: models.Admin = Depends(get_current_admin),
):
    if not verify_password(payload.current_password, admin.password_hash):
        raise HTTPException(status_code=400, detail="Joriy parol noto‘g‘ri")
    admin.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"ok": True}