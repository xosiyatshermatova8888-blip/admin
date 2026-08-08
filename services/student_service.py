from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import Group, Student


async def add_student(
    session: AsyncSession,
    full_name: str,
    phone: str = "",
    group_id: int | None = None,
    tg_user_id: int | None = None,
) -> Student:
    student = Student(full_name=full_name, phone=phone, group_id=group_id, tg_user_id=tg_user_id)
    session.add(student)
    await session.commit()
    await session.refresh(student)
    return student


async def get_student(session: AsyncSession, student_id: int) -> Student | None:
    stmt = (
        select(Student)
        .options(
            selectinload(Student.group),
            selectinload(Student.payments),
            selectinload(Student.coin_transactions),
        )
        .where(Student.id == student_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_students(session: AsyncSession, offset: int = 0, limit: int = 10) -> list[Student]:
    stmt = (
        select(Student)
        .options(selectinload(Student.group))
        .order_by(Student.id.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def count_students(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(Student.id)))
    return int(result.scalar_one() or 0)


async def delete_student(session: AsyncSession, student_id: int) -> bool:
    student = await session.get(Student, student_id)
    if not student:
        return False
    await session.delete(student)
    await session.commit()
    return True


async def assign_group(session: AsyncSession, student_id: int, group_id: int | None) -> Student | None:
    student = await session.get(Student, student_id)
    if not student:
        return None
    student.group_id = group_id
    await session.commit()
    await session.refresh(student)
    return student