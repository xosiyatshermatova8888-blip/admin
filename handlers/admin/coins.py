from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from db.session import async_session
from keyboards.inline import (
    cancel_kb,
    coin_list_kb,
    coin_menu_kb,
    student_selector_kb,
)
from services import coin_service, student_service
from states.admin_states import CoinAddStates, CoinRemoveStates
from utils.helpers import chunk_list, paginate
from . import IsAdmin

router = Router(name="admin_coins")


def _split_int(data: str) -> int:
    return int(data.rsplit(":", 1)[-1])


def _parse_amount(text: str) -> int | None:
    value = text.strip().replace(" ", "")
    if not value.isdigit() or int(value) <= 0:
        return None
    return int(value)


@router.callback_query(F.data.startswith("adm:coin:sel:"), IsAdmin())
async def coin_student_selector(callback: CallbackQuery):
    page = _split_int(callback.data)
    async with async_session() as session:
        total = await student_service.count_students(session)
        offset, total_pages = paginate(total, page)
        students = await student_service.list_students(session, offset=offset, limit=10)
    await callback.message.edit_text(
        "⭐️ Coin amalini qilmoqchi bo'lgan studentni tanlang:",
        reply_markup=student_selector_kb("adm:coin:choose", students, page, total_pages),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:coin:choose:"), IsAdmin())
async def coin_choose_student(callback: CallbackQuery):
    await _render_coin_menu(callback, _split_int(callback.data))


@router.callback_query(F.data.startswith("adm:coin:menu:"), IsAdmin())
async def coin_menu(callback: CallbackQuery):
    await _render_coin_menu(callback, _split_int(callback.data))


async def _render_coin_menu(callback: CallbackQuery, student_id: int):
    async with async_session() as session:
        student = await student_service.get_student(session, student_id)
        if not student:
            await callback.answer("❌ Student topilmadi")
            return
        txs = await coin_service.list_transactions(session, student_id)
    await callback.message.edit_text(
        f"⭐️ <b>Coin tizimi · {student.full_name}</b>\n\n"
        f"Balans: {student.coin_balance} ⭐️\n"
        f"Tranzaksiyalar: {len(txs)}",
        reply_markup=coin_menu_kb(student_id),
    )
    await callback.answer()


# ------------------------------------------------------------- Berish (FSM)
@router.callback_query(F.data.startswith("adm:coin:add:"), IsAdmin())
async def coin_add_start(callback: CallbackQuery, state: FSMContext):
    student_id = _split_int(callback.data)
    await state.update_data(student_id=student_id)
    await state.set_state(CoinAddStates.amount)
    await callback.message.edit_text(
        "⭐️ <b>Coin berish</b>\n\nNecha coin beramiz?",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(StateFilter(CoinAddStates.amount), IsAdmin())
async def coin_add_amount(message: Message, state: FSMContext):
    amount = _parse_amount(message.text)
    if amount is None:
        await message.answer("❌ Noto'g'ri son. Musbat butun son kiriting:")
        return
    await state.update_data(amount=amount)
    await state.set_state(CoinAddStates.reason)
    await message.answer(
        "💬 Sababini yozing (masalan: 'aktivlik uchun') yoki <i>skip</i>:",
        reply_markup=cancel_kb(),
    )


@router.message(StateFilter(CoinAddStates.reason), IsAdmin())
async def coin_add_reason(message: Message, state: FSMContext):
    reason = "" if message.text.strip().lower() in ("skip", "—", "-") else message.text.strip()
    data = await state.get_data()
    async with async_session() as session:
        student = await coin_service.change_balance(
            session, data["student_id"], data["amount"], reason
        )
    await state.clear()
    await message.answer(
        f"✅ <b>Coin berildi!</b>\n"
        f"👤 {student.full_name}\n"
        f"⭐️ +{data['amount']} coin\n"
        f"Balans: {student.coin_balance}\n"
        f"💬 {reason or 'izohsiz'}",
        reply_markup=coin_menu_kb(data["student_id"]),
    )


# ---------------------------------------------------------------- Olish (FSM)
@router.callback_query(F.data.startswith("adm:coin:rem:"), IsAdmin())
async def coin_remove_start(callback: CallbackQuery, state: FSMContext):
    student_id = _split_int(callback.data)
    await state.update_data(student_id=student_id)
    await state.set_state(CoinRemoveStates.amount)
    await callback.message.edit_text(
        "⭐️ <b>Coin olish</b>\n\nNecha coin olamiz?",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(StateFilter(CoinRemoveStates.amount), IsAdmin())
async def coin_remove_amount(message: Message, state: FSMContext):
    amount = _parse_amount(message.text)
    if amount is None:
        await message.answer("❌ Noto'g'ri son. Musbat son kiriting:")
        return
    data = await state.get_data()
    async with async_session() as session:
        student = await student_service.get_student(session, data["student_id"])
        if not student:
            await message.answer("❌ Student topilmadi.")
            return
        if student.coin_balance < amount:
            await message.answer(
                f"❌ Balansda yetarli coin yo'q. Joriy balans: {student.coin_balance} ⭐️"
            )
            return
    await state.update_data(amount=amount)
    await state.set_state(CoinRemoveStates.reason)
    await message.answer(
        "💬 Sabab yozing (yoki <i>skip</i>):",
        reply_markup=cancel_kb(),
    )


@router.message(StateFilter(CoinRemoveStates.reason), IsAdmin())
async def coin_remove_reason(message: Message, state: FSMContext):
    reason = "" if message.text.strip().lower() in ("skip", "—", "-") else message.text.strip()
    data = await state.get_data()
    async with async_session() as session:
        student = await coin_service.change_balance(
            session, data["student_id"], -data["amount"], reason
        )
    await state.clear()
    await message.answer(
        f"✅ <b>Coin ayirildi!</b>\n"
        f"👤 {student.full_name}\n"
        f"⭐️ -{data['amount']} coin\n"
        f"Balans: {student.coin_balance}\n"
        f"💬 {reason or 'izohsiz'}",
        reply_markup=coin_menu_kb(data["student_id"]),
    )


# ---------------------------------------------------------------- Tarix
@router.callback_query(F.data.startswith("adm:coin:list:"), IsAdmin())
async def coin_list(callback: CallbackQuery):
    parts = callback.data.split(":")
    student_id, page = int(parts[3]), int(parts[4])
    async with async_session() as session:
        student = await student_service.get_student(session, student_id)
        txs = await coin_service.list_transactions(session, student_id)
    pages = chunk_list(txs)
    total_pages = len(pages)
    page_items = pages[page - 1] if pages else []
    await callback.message.edit_text(
        f"📋 <b>Coin tarixi · {student.full_name}</b>\n"
        f"Balans: {student.coin_balance} ⭐️",
        reply_markup=coin_list_kb(page_items, page, total_pages),
    )
    await callback.answer()