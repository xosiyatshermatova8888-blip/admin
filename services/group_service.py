from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import Group, Student, Teacher


async def add_group(session: AsyncSession, name: str, teacher_id: int | None = None) -> Group:
    group = Group(name=name, teacher_id=teacher_id)
    session.add(group)
    await session.commit()
    await session.refresh(group)
    return group


async def get_group(session: AsyncSession, group_id: int) -> Group | None:
    stmt = (
        select(Group)
        .options(selectinload(Group.teacher), selectinload(Group.students))
        .where(Group.id == group_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_groups(
    session: AsyncSession, offset: int = 0, limit: int | None = None
) -> list[Group]:
    stmt = select(Group).order_by(Group.id.desc()).offset(offset)
    if limit is not None:
        stmt = stmt.limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def count_groups(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(Group.id)))
    return int(result.scalar_one() or 0)


async def delete_group(session: AsyncSession, group_id: int) -> bool:
    group = await session.get(Group, group_id)
    if not group:
        return False
    await session.delete(group)
    await session.commit()
    return True


async def set_teacher(session: AsyncSession, group_id: int, teacher_id: int | None) -> Group | None:
    group = await session.get(Group, group_id)
    if not group:
        return None
    group.teacher_id = teacher_id
    await session.commit()
    await session.refresh(group)
    return group


async def add_student_to_group(session: AsyncSession, group_id: int, student_id: int) -> Student | None:
    student = await session.get(Student, student_id)
    if not student:
        return None
    student.group_id = group_id
    await session.commit()
    await session.refresh(student)
    return student


async def remove_student_from_group(session: AsyncSession, group_id: int, student_id: int) -> Student | None:
    student = await session.get(Student, student_id)
    if not student or student.group_id != group_id:
        return None
    student.group_id = None
    await session.commit()
    await session.refresh(student)
    return student


async def students_not_in_group(session: AsyncSession, group_id: int | None = None) -> list[Student]:
    stmt = select(Student).order_by(Student.id.desc())
    result = await session.execute(stmt)
    students = list(result.scalars().all())
    if group_id is None:
        return students
    return [s for s in students if s.group_id != group_id]