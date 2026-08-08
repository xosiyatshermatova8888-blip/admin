from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import Teacher


async def add_teacher(
    session: AsyncSession,
    full_name: str,
    phone: str = "",
    subject: str = "",
    tg_user_id: int | None = None,
) -> Teacher:
    teacher = Teacher(full_name=full_name, phone=phone, subject=subject, tg_user_id=tg_user_id)
    session.add(teacher)
    await session.commit()
    await session.refresh(teacher)
    return teacher


async def get_teacher(session: AsyncSession, teacher_id: int) -> Teacher | None:
    stmt = (
        select(Teacher)
        .options(selectinload(Teacher.groups))
        .where(Teacher.id == teacher_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_teachers(
    session: AsyncSession, offset: int = 0, limit: int | None = None
) -> list[Teacher]:
    stmt = select(Teacher).order_by(Teacher.id.desc()).offset(offset)
    if limit is not None:
        stmt = stmt.limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def count_teachers(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(Teacher.id)))
    return int(result.scalar_one() or 0)


async def delete_teacher(session: AsyncSession, teacher_id: int) -> bool:
    teacher = await session.get(Teacher, teacher_id)
    if not teacher:
        return False
    await session.delete(teacher)
    await session.commit()
    return True