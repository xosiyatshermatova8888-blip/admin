from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.security import COOKIE_NAME, decode_access_token


def get_current_admin(request: Request, db: Session = Depends(get_db)) -> models.Admin:
    token = request.cookies.get(COOKIE_NAME)
    admin_id = decode_access_token(token) if token else None
    if admin_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Avtorizatsiya talab qilinadi"
        )
    admin = db.get(models.Admin, admin_id)
    if admin is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin topilmadi"
        )
    return admin