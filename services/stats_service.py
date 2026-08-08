from sqlalchemy.ext.asyncio import AsyncSession

from .coin_service import total_coins_given
from .group_service import count_groups
from .payment_service import total_payments_sum
from .student_service import count_students
from .teacher_service import count_teachers


async def get_statistics(session: AsyncSession) -> dict:
    return {
        "teachers": await count_teachers(session),
        "students": await count_students(session),
        "groups": await count_groups(session),
        "payments_sum": await total_payments_sum(session),
        "coins_given": await total_coins_given(session),
    }