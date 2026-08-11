import random
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.config import settings
from app.security import hash_password

TODAY = date.today()

PLAN_TYPES = [
    {"name": "1 oy", "duration_days": 30, "price": 300_000, "comment": "Bir oylik abonement"},
    {"name": "3 oy", "duration_days": 90, "price": 750_000, "comment": "Uch oylik abonement"},
    {"name": "6 oy", "duration_days": 180, "price": 1_320_000, "comment": "Olti oylik abonement"},
    {"name": "12 oy", "duration_days": 365, "price": 2_200_000, "comment": "Yillik abonement"},
]

FIRST_NAMES = ["Aziz", "Jasur", "Sardor", "Bekzod", "Dilshod", "Farrux", "Gulnora", "Madina", "Nilufar", "Shahzoda", "Otabek", "Rustam", "Timur", "Zarina", "Kamola"]
LAST_NAMES = ["Karimov", "Aliyev", "Rahimov", "Toshpulatov", "Yusupov", "Saidov", "Nazarov", "Islomov", "Botirova", "Umarova"]
PHONES = ["90", "91", "93", "94", "97", "98", "99"]


def seed_admin(db: Session) -> None:
    admin = db.scalar(select(models.Admin).where(models.Admin.username == settings.admin_username))
    if admin:
        return
    db.add(
        models.Admin(
            username=settings.admin_username,
            password_hash=hash_password(settings.admin_password),
            full_name="Bosh Administrator",
        )
    )
    db.commit()


def seed_membership_types(db: Session) -> None:
    if db.scalar(select(models.MembershipType).limit(1)):
        return
    for plan in PLAN_TYPES:
        db.add(models.MembershipType(**plan))
    db.commit()


def _random_phone() -> str:
    return "+998" + random.choice(PHONES) + "".join(str(random.randint(0, 9)) for _ in range(7))


def seed_demo(db: Session) -> None:
    if not settings.seed_demo_data:
        return
    if db.scalar(select(models.Client).limit(1)):
        return

    types = db.scalars(select(models.MembershipType).where(models.MembershipType.is_active)).all()
    today = date.today()

    for i in range(24):
        gender = "male" if i % 3 != 0 else "female"
        client = models.Client(
            first_name=random.choice(FIRST_NAMES),
            last_name=random.choice(LAST_NAMES),
            phone=_random_phone(),
            gender=gender,
            birth_date=today - timedelta(days=random.randint(7300, 14000)),
            registered_date=today - timedelta(days=random.randint(0, 330)),
            note="",
        )
        db.add(client)
        db.flush()

        if random.random() < 0.85 and types:
            mem_type = random.choice(types)
            start = today - timedelta(days=random.randint(0, mem_type.duration_days + 30))
            end = start + timedelta(days=mem_type.duration_days)
            paid = random.choice([0, mem_type.price, mem_type.price // 2])
            membership = models.Membership(
                client_id=client.id,
                type_id=mem_type.id,
                start_date=start,
                end_date=end,
                price=mem_type.price,
            )
            db.add(membership)
            db.flush()
            if paid > 0:
                db.add(
                    models.Payment(
                        client_id=client.id,
                        membership_id=membership.id,
                        amount=paid,
                        paid_date=start + timedelta(days=random.randint(0, 5)),
                        payment_type=random.choice(models.PAYMENT_TYPES),
                    )
                )
        if random.random() < 0.6:
            d = today - timedelta(days=random.randint(0, 45))
            entered = datetime(d.year, d.month, d.day, random.randint(8, 20), random.randint(0, 59))
            db.add(
                models.Visit(
                    client_id=client.id,
                    visit_date=d,
                    entered_at=entered,
                    exited_at=entered + timedelta(minutes=random.randint(40, 120)),
                )
            )
    db.commit()