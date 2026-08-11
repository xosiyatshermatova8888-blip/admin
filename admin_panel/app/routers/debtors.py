from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.deps import get_current_admin
from app.services import membership_debt, membership_paid_amount

router = APIRouter(prefix="/api/debtors", tags=["debtors"])

TODAY = date.today()


@router.get("")
def list_debtors(db: Session = Depends(get_db), _admin: models.Admin = Depends(get_current_admin)):
    memberships = db.scalars(
        select(models.Membership).where(models.Membership.end_date >= TODAY)
    ).all()

    rows = []
    for m in memberships:
        paid = membership_paid_amount(db, m)
        debt = max(0, m.price - paid)
        if debt <= 0:
            continue
        rows.append(
            {
                "id": m.id,
                "client_id": m.client_id,
                "client_name": m.client.full_name,
                "client_phone": m.client.phone,
                "type_name": m.membership_type.name,
                "start_date": m.start_date.strftime("%Y-%m-%d"),
                "end_date": m.end_date.strftime("%Y-%m-%d"),
                "price": m.price,
                "paid": paid,
                "debt": debt,
                "days_left": m.days_left,
            }
        )

    rows.sort(key=lambda r: r["debt"], reverse=True)
    total_debt = sum(r["debt"] for r in rows)
    return {"items": rows, "total_debt": total_debt, "count": len(rows)}