from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import Payment, Student


async def add_payment(
    session: AsyncSession,
    student_id: int,
    amount: int,
    comment: str = "",
    paid_date: date | None = None,
) -> Payment | None:
    student = await session.get(Student, student_id)
    if not student:
        return None
    payment = Payment(
        student_id=student_id,
        amount=amount,
        comment=comment,
        paid_date=paid_date or date.today(),
    )
    session.add(payment)
    await session.commit()
    await session.refresh(payment)
    return payment


async def list_payments(session: AsyncSession, student_id: int) -> list[Payment]:
    stmt = (
        select(Payment)
        .where(Payment.student_id == student_id)
        .order_by(Payment.paid_date.desc(), Payment.id.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_payment(session: AsyncSession, payment_id: int) -> Payment | None:
    return await session.get(Payment, payment_id)


async def delete_payment(session: AsyncSession, payment_id: int) -> bool:
    payment = await session.get(Payment, payment_id)
    if not payment:
        return False
    await session.delete(payment)
    await session.commit()
    return True


async def total_payments_sum(session: AsyncSession) -> int:
    result = await session.execute(select(func.coalesce(func.sum(Payment.amount), 0)))
    return int(result.scalar_one())


async def payments_sum_for_student(session: AsyncSession, student_id: int) -> int:
    result = await session.execute(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.student_id == student_id)
    )
    return int(result.scalar_one())