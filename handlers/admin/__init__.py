from aiogram import Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message

from config import settings


class IsAdmin(BaseFilter):
    async def __call__(self, event: Message | CallbackQuery) -> bool:
        user = getattr(event, "from_user", None)
        return user is not None and user.id in settings.admin_ids


from .menu import router as menu_router  # noqa: E402
from .teachers import router as teachers_router  # noqa: E402
from .students import router as students_router  # noqa: E402
from .groups import router as groups_router  # noqa: E402
from .payments import router as payments_router  # noqa: E402
from .coins import router as coins_router  # noqa: E402
from .stats import router as stats_router  # noqa: E402


admin_router = Router(name="admin")
admin_router.include_routers(
    menu_router,
    teachers_router,
    students_router,
    groups_router,
    payments_router,
    coins_router,
    stats_router,
)