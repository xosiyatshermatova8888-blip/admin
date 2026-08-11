from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.deps import get_current_admin
from app.services import (
    count_active_memberships,
    count_debtor_clients,
    count_expired_memberships,
    count_expiring_memberships,
    count_visits_on,
    revenue_between,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

TODAY = date.today()


def _last_days(db: Session, days: int):
    start = TODAY - timedelta(days=days - 1)
    rows = db.execute(
        select(models.Payment.paid_date, func.sum(models.Payment.amount))
        .where(models.Payment.paid_date >= start, models.Payment.paid_date <= TODAY)
        .group_by(models.Payment.paid_date)
    ).all()
    by_date = {d: int(s or 0) for d, s in rows}
    return [by_date.get(start + timedelta(days=i), 0) for i in range(days)]


@router.get("")
def dashboard(db: Session = Depends(get_db), _admin: models.Admin = Depends(get_current_admin)):
    total_clients = int(db.scalar(select(func.count(models.Client.id))) or 0)
    active = count_active_memberships(db)
    expired = count_expired_memberships(db)
    expiring_3 = count_expiring_memberships(db, 3)
    expiring_7 = count_expiring_memberships(db, 7)
    visits_today = count_visits_on(db, TODAY)
    revenue_today = revenue_between(db, TODAY, TODAY)
    month_start = TODAY.replace(day=1)
    revenue_month = revenue_between(db, month_start, TODAY)
    debtor_count, debtor_total = count_debtor_clients(db)

    return {
        "total_clients": total_clients,
        "active_memberships": active,
        "expired_memberships": expired,
        "expiring_3": expiring_3,
        "expiring_7": expiring_7,
        "visits_today": visits_today,
        "revenue_today": revenue_today,
        "revenue_month": revenue_month,
        "debtor_count": debtor_count,
        "debtor_total": debtor_total,
        "charts": {
            "revenue_14d": _last_days(db, 14),
            "visits_14d": [
                count_visits_on(db, TODAY - timedelta(days=13 - i)) for i in range(14)
            ],
            "labels_14d": [
                (TODAY - timedelta(days=13 - i)).strftime("%d.%m") for i in range(14)
            ],
        },
        "status_distribution": {
            "active": active,
            "expiring": expiring_7,
            "expired": expired,
            "debtor": debtor_count,
        },
    }