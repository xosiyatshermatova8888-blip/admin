from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app import models

TODAY = date.today()


def membership_paid_amount(db: Session, membership: models.Membership) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(models.Payment.amount), 0)).where(
            models.Payment.membership_id == membership.id
        )
    )
    return int(total or 0)


def membership_debt(db: Session, membership: models.Membership) -> int:
    return max(0, membership.price - membership_paid_amount(db, membership))


def client_total_paid(db: Session, client: models.Client) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(models.Payment.amount), 0)).where(
            models.Payment.client_id == client.id
        )
    )
    return int(total or 0)


def client_membership_status(membership: models.Membership, debt: int) -> str:
    if membership.end_date < TODAY:
        return "expired"
    if debt > 0:
        return "debtor"
    if membership.end_date <= TODAY + timedelta(days=7):
        return "expiring"
    return "active"


def client_status(db: Session, client: models.Client) -> str:
    memberships = client.memberships
    if not memberships:
        return "none"
    latest = max(memberships, key=lambda m: (m.end_date, m.id))
    debt = membership_debt(db, latest)
    return client_membership_status(latest, debt)


def get_client_or_404(db: Session, client_id: int) -> models.Client:
    client = db.get(models.Client, client_id)
    if not client:
        raise LookupError("Mijoz topilmadi")
    return client


def current_membership(db: Session, client: models.Client) -> models.Membership | None:
    active = [m for m in client.memberships if m.end_date >= TODAY]
    if not active:
        return None
    return max(active, key=lambda m: (m.end_date, m.id))


def visit_serialize(visit: models.Visit) -> dict:
    return {
        "id": visit.id,
        "client_id": visit.client_id,
        "client_name": visit.client.full_name,
        "visit_date": str(visit.visit_date),
        "entered_at": visit.entered_at.strftime("%d.%m.%Y %H:%M") if visit.entered_at else None,
        "exited_at": visit.exited_at.strftime("%d.%m.%Y %H:%M") if visit.exited_at else None,
        "note": visit.note,
    }


def payment_serialize(db: Session, payment: models.Payment) -> dict:
    return {
        "id": payment.id,
        "client_id": payment.client_id,
        "client_name": payment.client.full_name,
        "membership_id": payment.membership_id,
        "membership_name": (
            f"{payment.membership.membership_type.name} ({payment.membership.start_date} — {payment.membership.end_date})"
            if payment.membership
            else None
        ),
        "amount": payment.amount,
        "paid_date": payment.paid_date.strftime("%Y-%m-%d"),
        "payment_type": payment.payment_type,
        "comment": payment.comment,
    }


def membership_serialize(db: Session, membership: models.Membership) -> dict:
    paid = membership_paid_amount(db, membership)
    return {
        "id": membership.id,
        "client_id": membership.client_id,
        "type_id": membership.type_id,
        "type_name": membership.membership_type.name,
        "start_date": membership.start_date.strftime("%Y-%m-%d"),
        "end_date": membership.end_date.strftime("%Y-%m-%d"),
        "price": membership.price,
        "paid": paid,
        "debt": max(0, membership.price - paid),
        "days_left": membership.days_left,
        "status": client_membership_status(membership, paid),
        "note": membership.note,
    }


def client_serialize(db: Session, client: models.Client) -> dict:
    paid = client_total_paid(db, client)
    current = current_membership(db, client)
    return {
        "id": client.id,
        "first_name": client.first_name,
        "last_name": client.last_name,
        "full_name": client.full_name,
        "phone": client.phone,
        "birth_date": str(client.birth_date) if client.birth_date else None,
        "gender": client.gender,
        "note": client.note,
        "registered_date": str(client.registered_date),
        "created_at": client.created_at.strftime("%Y-%m-%d %H:%M") if client.created_at else None,
        "total_paid": paid,
        "status": client_status(db, client),
        "current_membership": membership_serialize(db, current) if current else None,
    }


def client_detail_serialize(db: Session, client: models.Client) -> dict:
    data = client_serialize(db, client)
    data["memberships"] = [membership_serialize(db, m) for m in client.memberships]
    data["payments"] = [payment_serialize(db, p) for p in client.payments]
    current = current_membership(db, client)
    data["current_membership"] = membership_serialize(db, current) if current else None
    data["active_memberships_count"] = len([m for m in client.memberships if m.end_date >= TODAY])
    data["expired_memberships_count"] = len([m for m in client.memberships if m.end_date < TODAY])
    data["visits_count"] = len(client.visits)
    return data


def start_of_day(d: date) -> datetime:
    return datetime.combine(d, time.min)


def end_of_day(d: date) -> datetime:
    return datetime.combine(d, time.max)


def revenue_between(db: Session, start: date, end: date) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(models.Payment.amount), 0)).where(
            models.Payment.paid_date >= start, models.Payment.paid_date <= end
        )
    )
    return int(total or 0)


def count_active_memberships(db: Session, on_date: date | None = None) -> int:
    ref = on_date or TODAY
    return int(
        db.scalar(
            select(func.count(models.Membership.id)).where(models.Membership.end_date >= ref)
        )
        or 0
    )


def count_expired_memberships(db: Session) -> int:
    return int(
        db.scalar(
            select(func.count(models.Membership.id)).where(models.Membership.end_date < TODAY)
        )
        or 0
    )


def count_expiring_memberships(db: Session, days: int) -> int:
    limit = TODAY + timedelta(days=days)
    return int(
        db.scalar(
            select(func.count(models.Membership.id)).where(
                models.Membership.end_date >= TODAY, models.Membership.end_date <= limit
            )
        )
        or 0
    )


def count_visits_on(db: Session, day: date) -> int:
    return int(
        db.scalar(
            select(func.count(models.Visit.id)).where(models.Visit.visit_date == day)
        )
        or 0
    )


def count_debtor_clients(db: Session) -> tuple[int, int]:
    memberships = db.execute(
        select(models.Membership).options(selectinload(models.Membership.payments)).where(
            models.Membership.end_date >= TODAY
        )
    ).scalars().all()
    clients_with_debt: set[int] = set()
    total_debt = 0
    for m in memberships:
        paid = m.payments and sum(p.amount for p in m.payments) or 0
        debt = max(0, m.price - paid)
        if debt > 0:
            clients_with_debt.add(m.client_id)
            total_debt += debt
    return len(clients_with_debt), total_debt