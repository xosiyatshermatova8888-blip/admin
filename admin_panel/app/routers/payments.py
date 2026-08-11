from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.deps import get_current_admin
from app.schemas import PaymentCreate, PaymentUpdate
from app.services import payment_serialize

router = APIRouter(prefix="/api/payments", tags=["payments"])


@router.get("")
def list_payments(
    db: Session = Depends(get_db),
    _admin: models.Admin = Depends(get_current_admin),
    q: str = Query(default="", max_length=200),
    payment_type: str = Query(default="", pattern="^(cash|card|transfer|)$"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=25, ge=1, le=100),
):
    stmt = select(models.Payment)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.join(models.Client, models.Payment.client_id == models.Client.id).where(
            or_(
                models.Client.first_name.ilike(like),
                models.Client.last_name.ilike(like),
                models.Client.phone.ilike(like),
            )
        )
    if payment_type:
        stmt = stmt.where(models.Payment.payment_type == payment_type)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(desc(models.Payment.paid_date), desc(models.Payment.id))
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return {
        "items": [payment_serialize(db, p) for p in rows],
        "total": total,
        "page": page,
        "size": size,
        "pages": max(1, (total + size - 1) // size),
    }


@router.get("/{payment_id}")
def get_payment(
    payment_id: int, db: Session = Depends(get_db), _admin: models.Admin = Depends(get_current_admin)
):
    payment = db.get(models.Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="To‘lov topilmadi")
    return payment_serialize(db, payment)


@router.post("", status_code=201)
def create_payment(
    payload: PaymentCreate,
    db: Session = Depends(get_db),
    _admin: models.Admin = Depends(get_current_admin),
):
    if not db.get(models.Client, payload.client_id):
        raise HTTPException(status_code=404, detail="Mijoz topilmadi")
    if payload.membership_id:
        membership = db.get(models.Membership, payload.membership_id)
        if not membership or membership.client_id != payload.client_id:
            raise HTTPException(status_code=400, detail="Abonement mijozga tegishli emas")
    payment = models.Payment(**payload.model_dump())
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment_serialize(db, payment)


@router.put("/{payment_id}")
def update_payment(
    payment_id: int,
    payload: PaymentUpdate,
    db: Session = Depends(get_db),
    _admin: models.Admin = Depends(get_current_admin),
):
    payment = db.get(models.Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="To‘lov topilmadi")
    if payload.membership_id:
        membership = db.get(models.Membership, payload.membership_id)
        if not membership or membership.client_id != payment.client_id:
            raise HTTPException(status_code=400, detail="Abonement mijozga tegishli emas")
    for key, value in payload.model_dump().items():
        setattr(payment, key, value)
    db.commit()
    db.refresh(payment)
    return payment_serialize(db, payment)


@router.delete("/{payment_id}", status_code=204)
def delete_payment(
    payment_id: int, db: Session = Depends(get_db), _admin: models.Admin = Depends(get_current_admin)
):
    payment = db.get(models.Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="To‘lov topilmadi")
    db.delete(payment)
    db.commit()
    return None