from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import CoinTransaction, Student


async def change_balance(
    session: AsyncSession,
    student_id: int,
    amount: int,
    reason: str = "",
) -> Student | None:
    """amount musbat -> balansga qo'shish, manfiy -> ayirish."""
    student = await session.get(Student, student_id)
    if not student:
        return None
    student.coin_balance += amount
    session.add(
        CoinTransaction(
            student_id=student_id,
            amount=amount,
            reason=reason,
        )
    )
    await session.commit()
    await session.refresh(student)
    return student


async def list_transactions(session: AsyncSession, student_id: int) -> list[CoinTransaction]:
    stmt = (
        select(CoinTransaction)
        .where(CoinTransaction.student_id == student_id)
        .order_by(CoinTransaction.id.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def delete_transaction(session: AsyncSession, transaction_id: int) -> bool:
    """Tranzaksiyani o'chiradi va balansni teskari qaytaradi."""
    tx = await session.get(CoinTransaction, transaction_id)
    if not tx:
        return False
    student = await session.get(Student, tx.student_id)
    if student:
        student.coin_balance -= tx.amount
    await session.delete(tx)
    await session.commit()
    return True


async def total_coins_given(session: AsyncSession) -> int:
    result = await session.execute(
        select(func.coalesce(func.sum(CoinTransaction.amount), 0))
    )
    return int(result.scalar_one())