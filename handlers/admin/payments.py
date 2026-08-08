from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from db.session import async_session
from keyboards.inline import (
    cancel_kb,
    confirm_kb,
    payment_menu_kb,
    payments_list_kb,
    student_selector_kb,
)
from services import payment_service, student_service
from states.admin_states import PaymentStates
from utils.helpers import PER_PAGE, chunk_list, format_money, paginate
from . import IsAdmin

router = Router(name="admin_payments")


def _split_int(data: str) -> int:
    return int(data.rsplit(":", 1)[-1])


@router.callback_query(F.data.startswith("adm:pay:sel:"), IsAdmin())
async def payment_student_selector(callback: CallbackQuery):
    page = _split_int(callback.data)
    async with async_session() as session:
        total = await student_service.count_students(session)
        offset, total_pages = paginate(total, page)
        students = await student_service.list_students(session, offset=offset, limit=10)
    await callback.message.edit_text(
        "💡 To'lov amalini bajarmoqchi bo'lgan studentni tanlang:",
        reply_markup=student_selector_kb("adm:pay:choose", students, page, total_pages),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:pay:choose:"), IsAdmin())
async def payment_choose_student(callback: CallbackQuery):
    student_id = _split_int(callback.data)
    await _render_payment_menu(callback, student_id)


async def _render_payment_menu(callback: CallbackQuery, student_id: int):
    async with async_session() as session:
        student = await student_service.get_student(session, student_id)
        if not student:
            await callback.answer("❌ Student topilmadi")
            return
        total = await payment_service.payments_sum_for_student(session, student_id)
        count = len(student.payments)
    await callback.message.edit_text(
        f"💰 <b>To'lovlar · {student.full_name}</b>\n\n"
        f"📅 To'lovlar soni: {count}\n"
        f"💰 Umumiy: {format_money(total)} so'm",
        reply_markup=payment_menu_kb(student_id),
    )
    await callback.answer()


# ------------------------------------------------------------- To'lov qo'shish (FSM)
@router.callback_query(F.data.startswith("adm:pay:add:"), IsAdmin())
async def payment_add_start(callback: CallbackQuery, state: FSMContext):
    student_id = _split_int(callback.data)
    await state.update_data(student_id=student_id)
    await state.set_state(PaymentStates.amount)
    await callback.message.edit_text(
        "💰 <b>To'lov qo'shish</b>\n\nSummani kiriting (so'mda):",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(StateFilter(PaymentStates.amount), IsAdmin())
async def payment_add_amount(message: Message, state: FSMContext):
    amount_str = message.text.strip().replace(" ", "")
    if not amount_str.isdigit() or int(amount_str) <= 0:
        await message.answer("❌ Noto'g'ri summa. Faqat musbat son kiriting:")
        return
    await state.update_data(amount=int(amount_str))
    await state.set_state(PaymentStates.comment)
    await message.answer(
        "💬 Izoh kiriting (masalan: 'May oyi to\'lovi') yoki <i>skip</i>:",
        reply_markup=cancel_kb(),
    )


@router.message(StateFilter(PaymentStates.comment), IsAdmin())
async def payment_add_comment(message: Message, state: FSMContext):
    comment = "" if message.text.strip().lower() in ("skip", "—", "-") else message.text.strip()
    data = await state.get_data()
    async with async_session() as session:
        payment = await payment_service.add_payment(
            session,
            student_id=data["student_id"],
            amount=data["amount"],
            comment=comment,
        )
        student = await student_service.get_student(session, data["student_id"])
    await state.clear()
    await message.answer(
        f"✅ <b>To'lov qo'shildi!</b>\n"
        f"👤 {student.full_name}\n"
        f"💰 {format_money(data['amount'])} so'm\n"
        f"💝 {comment or 'izohsiz'}",
        reply_markup=payment_menu_kb(data["student_id"]),
    )


# ------------------------------------------------------------- Ro'yxat / tarix
@router.callback_query(F.data.startswith("adm:pay:list:"), IsAdmin())
async def payment_list(callback: CallbackQuery):
    parts = callback.data.split(":")
    student_id, page = int(parts[3]), int(parts[4])
    async with async_session() as session:
        student = await student_service.get_student(session, student_id)
        if not student:
            await callback.answer("❌ Student topilmadi")
            return
        payments = await payment_service.list_payments(session, student_id)
    pages = chunk_list(payments)
    total_pages = len(pages)
    page_items = pages[page - 1] if pages else []
    await callback.message.edit_text(
        f"📋 <b>To'lovlar tarixi · {student.full_name}</b>\n"
        f"💰 Umumiy: {format_money(sum(p.amount for p in payments))} so'm\n\n"
        "To'lov ustiga bosib o'chirasiz:",
        reply_markup=payments_list_kb(page_items, page, total_pages),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:pay:del:"), IsAdmin())
async def payment_confirm_delete(callback: CallbackQuery):
    payment_id = _split_int(callback.data)
    async with async_session() as session:
        payment = await payment_service.get_payment(session, payment_id)
        if not payment:
            await callback.answer("❌ To'lov topilmadi")
            return
        student_id = payment.student_id
    await callback.message.edit_text(
        "🗑 Bu to'lovni o'chirasizmi?",
        reply_markup=confirm_kb(
            f"adm:pay:delyes:{payment_id}",
            f"adm:pay:list:{student_id}:1",
        ),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:pay:delyes:"), IsAdmin())
async def payment_do_delete(callback: CallbackQuery):
    payment_id = _split_int(callback.data)
    async with async_session() as session:
        payment = await payment_service.get_payment(session, payment_id)
        ok = await payment_service.delete_payment(session, payment_id)
        student_id = payment.student_id if payment else None
    if ok and student_id:
        await callback.message.edit_text(
            "✅ To'lov o'chirildi.",
            reply_markup=payment_menu_kb(student_id),
        )
    else:
        await callback.message.edit_text("❌ Xatolik yuz berdi.")
    await callback.answer()