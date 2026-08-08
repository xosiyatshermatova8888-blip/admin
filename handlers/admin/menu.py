from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from keyboards.inline import CANCEL_DATA, NOOP_DATA, admin_panel_kb
from . import IsAdmin

router = Router(name="admin_menu")

MENU_TEXT = (
    "🎛️ <b>Admin panel</b>\n"
    "Quyidagi bo'limlardan birini tanlang:"
)


@router.message(Command("start", "admin"), IsAdmin())
async def admin_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(MENU_TEXT, reply_markup=admin_panel_kb())


@router.message(Command("start", "admin"), ~IsAdmin())
async def admin_start_not_admin(message: Message):
    await message.answer("❌ Siz admin emassiz.")


@router.message(Command("cancel"), IsAdmin())
async def admin_cancel(message: Message, state: FSMContext):
    current = await state.get_state()
    await state.clear()
    if current:
        await message.answer("🧹 Amal bekor qilindi.", reply_markup=admin_panel_kb())
    else:
        await message.answer("Faol amal topilmadi.")


@router.callback_query(F.data == "adm:m", IsAdmin())
async def main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(MENU_TEXT, reply_markup=admin_panel_kb())
    await callback.answer()


@router.callback_query(F.data == CANCEL_DATA, IsAdmin())
async def cancel_fsm(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
    await callback.answer()


@router.callback_query(F.data == NOOP_DATA, IsAdmin())
async def noop(callback: CallbackQuery):
    await callback.answer()