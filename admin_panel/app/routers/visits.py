from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.deps import get_current_admin
from app.schemas import VisitCreate, VisitUpdate
from app.services import visit_serialize

router = APIRouter(prefix="/api/visits", tags=["visits"])


@router.get("")
def list_visits(
    db: Session = Depends(get_db),
    _admin: models.Admin = Depends(get_current_admin),
    day: date | None = None,
    client_id: int | None = None,
    q: str = Query(default="", max_length=200),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=25, ge=1, le=100),
):
    stmt = select(models.Visit)
    if day:
        stmt = stmt.where(models.Visit.visit_date == day)
    if client_id:
        stmt = stmt.where(models.Visit.client_id == client_id)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.join(models.Client, models.Visit.client_id == models.Client.id).where(
            (models.Client.first_name + " " + models.Client.last_name).ilike(like)
            | models.Client.phone.ilike(like)
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(desc(models.Visit.entered_at)).offset((page - 1) * size).limit(size)
    ).all()
    return {
        "items": [visit_serialize(v) for v in rows],
        "total": total,
        "page": page,
        "size": size,
        "pages": max(1, (total + size - 1) // size),
    }


@router.post("", status_code=201)
def check_in(
    payload: VisitCreate,
    db: Session = Depends(get_db),
    _admin: models.Admin = Depends(get_current_admin),
):
    client = db.get(models.Client, payload.client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Mijoz topilmadi")
    visit = models.Visit(
        client_id=client.id,
        visit_date=date.today(),
        entered_at=datetime.now(),
        note=payload.note,
    )
    db.add(visit)
    db.commit()
    db.refresh(visit)
    return visit_serialize(visit)


@router.put("/{visit_id}/checkout")
def check_out(
    visit_id: int, db: Session = Depends(get_db), _admin: models.Admin = Depends(get_current_admin)
):
    visit = db.get(models.Visit, visit_id)
    if not visit:
        raise HTTPException(status_code=404, detail="Tashrif topilmadi")
    if visit.exited_at is not None:
        raise HTTPException(status_code=400, detail="Tashrif allaqachon yopilgan")
    visit.exited_at = datetime.now()
    db.commit()
    db.refresh(visit)
    return visit_serialize(visit)


@router.put("/{visit_id}")
def update_visit(
    visit_id: int,
    payload: VisitUpdate,
    db: Session = Depends(get_db),
    _admin: models.Admin = Depends(get_current_admin),
):
    visit = db.get(models.Visit, visit_id)
    if not visit:
        raise HTTPException(status_code=404, detail="Tashrif topilmadi")
    if payload.exited_at:
        visit.exited_at = payload.exited_at
    if payload.note:
        visit.note = payload.note
    db.commit()
    db.refresh(visit)
    return visit_serialize(visit)


@router.delete("/{visit_id}", status_code=204)
def delete_visit(
    visit_id: int, db: Session = Depends(get_db), _admin: models.Admin = Depends(get_current_admin)
):
    visit = db.get(models.Visit, visit_id)
    if not visit:
        raise HTTPException(status_code=404, detail="Tashrif topilmadi")
    db.delete(visit)
    db.commit()
    return None