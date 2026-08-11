from calendar import month_name
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.deps import get_current_admin
from app.services import (
    count_active_memberships,
    count_visits_on,
    revenue_between,
)

router = APIRouter(prefix="/api/statistics", tags=["statistics"])

TODAY = date.today()


def _month_series(months: int):
    result = []
    for i in range(months - 1, -1, -1):
        first = (TODAY.replace(day=1) - timedelta(days=31 * i)).replace(day=1)
        last = (first + timedelta(days=35)).replace(day=1) - timedelta(days=1)
        result.append((first, last))
    return result


@router.get("/summary")
def summary(db: Session = Depends(get_db), _admin: models.Admin = Depends(get_current_admin)):
    year = TODAY.year
    year_start = date(year, 1, 1)
    year_end = date(year, 12, 31)

    month_start = TODAY.replace(day=1)
    week_start = TODAY - timedelta(days=TODAY.weekday())

    new_clients_year = int(
        db.scalar(
            select(func.count(models.Client.id)).where(
                models.Client.registered_date >= year_start, models.Client.registered_date <= year_end
            )
        )
        or 0
    )
    new_clients_month = int(
        db.scalar(
            select(func.count(models.Client.id)).where(
                models.Client.registered_date >= month_start, models.Client.registered_date <= TODAY
            )
        )
        or 0
    )

    months_series = _month_series(12)
    labels = [month_name[m[0].month] for m in months_series]
    revenue_monthly = [revenue_between(db, m[0], m[1]) for m in months_series]

    week_series = _week_series(8)
    revenue_weekly = [revenue_between(db, w[0], w[1]) for w in week_series]
    week_labels = [f"{(w[0]).strftime('%d.%m')}–{(w[1]).strftime('%d.%m')}" for w in week_series]

    last30 = [(TODAY - timedelta(days=i)) for i in range(29, -1, -1)]
    revenue_daily = [revenue_between(db, d, d) for d in last30]
    visits_daily = [count_visits_on(db, d) for d in last30]
    day_labels = [d.strftime("%d.%m") for d in last30]

    new_clients_monthly = []
    for m in months_series:
        new_clients_monthly.append(
            int(
                db.scalar(
                    select(func.count(models.Client.id)).where(
                        models.Client.registered_date >= m[0], models.Client.registered_date <= m[1]
                    )
                )
                or 0
            )
        )

    visits_total = int(db.scalar(select(func.count(models.Visit.id))) or 0)
    active = count_active_memberships(db)
    expired = int(
        db.scalar(select(func.count(models.Membership.id)).where(models.Membership.end_date < TODAY))
        or 0
    )

    from app.services import count_debtor_clients, count_expiring_memberships

    debtor_count, _ = count_debtor_clients(db)
    expiring_now = count_expiring_memberships(db, 7)

    return {
        "revenue": {
            "today": revenue_between(db, TODAY, TODAY),
            "week": revenue_between(db, week_start, TODAY),
            "month": revenue_between(db, month_start, TODAY),
            "year": revenue_between(db, year_start, year_end),
        },
        "clients": {
            "new_this_month": new_clients_month,
            "new_this_year": new_clients_year,
            "total": int(db.scalar(select(func.count(models.Client.id))) or 0),
            "monthly": new_clients_monthly,
        },
        "memberships": {
            "active": active,
            "expired": expired,
            "expiring_now": expiring_now,
            "debtor_now": debtor_count,
        },
        "visits": {"total": visits_total, "today": count_visits_on(db, TODAY)},
        "charts": {
            "revenue_monthly": revenue_monthly,
            "revenue_monthly_labels": labels,
            "revenue_weekly": revenue_weekly,
            "revenue_weekly_labels": week_labels,
            "revenue_daily": revenue_daily,
            "visits_daily": visits_daily,
            "day_labels": day_labels,
        },
    }


def _week_series(weeks: int):
    this_monday = TODAY - timedelta(days=TODAY.weekday())
    result = []
    for i in range(weeks - 1, -1, -1):
        start = this_monday - timedelta(days=7 * i)
        result.append((start, min(start + timedelta(days=6), TODAY)))
    return result