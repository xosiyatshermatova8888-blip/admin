from aiogram import F, Router
from aiogram.types import CallbackQuery

from db.session import async_session
from keyboards.inline import main_back_kb
from services import stats_service
from utils.helpers import format_money
from . import IsAdmin

router = Router(name="admin_stats")


@router.callback_query(F.data == "adm:stats", IsAdmin())
async def show_statistics(callback: CallbackQuery):
    async with async_session() as session:
        data = await stats_service.get_statistics(session)
    text = (
        "📊 <b>Umumiy statistika</b>\n\n"
        f"👨‍🏫 O'qituvchilar: <b>{data['teachers']}</b>\n"
        f"👨‍🎓 Studentlar: <b>{data['students']}</b>\n"
        f"📚 Guruhlar: <b>{data['groups']}</b>\n\n"
        f"💰 Umumiy to'lovlar: <b>{format_money(data['payments_sum'])} so'm</b>\n"
        f"⭐️ Umumiy berilgan coin: <b>{data['coins_given']}</b>"
    )
    await callback.message.edit_text(text, reply_markup=main_back_kb())
    await callback.answer()