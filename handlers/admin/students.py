from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from db.session import async_session
from keyboards.inline import (
    assign_group_kb,
    cancel_kb,
    confirm_kb,
    form_group_select_kb,
    student_menu_kb,
    student_view_kb,
    students_list_kb,
)
from services import group_service, payment_service, student_service
from states.admin_states import StudentStates
from utils.helpers import format_money, paginate
from . import IsAdmin

router = Router(name="admin_students")

STUDENT_MENU_TEXT = "👨‍🎓 <b>Studentlar bo'limi</b>\n\nAmallardan birini tanlang:"


def _split_int(data: str) -> int:
    return int(data.rsplit(":", 1)[-1])


@router.callback_query(F.data == "adm:st:menu", IsAdmin())
async def student_menu(callback: CallbackQuery):
    await callback.message.edit_text(STUDENT_MENU_TEXT, reply_markup=student_menu_kb())
    await callback.answer()


# ------------------------------------------------------------- Qo'shish (FSM)
@router.callback_query(F.data == "adm:st:add", IsAdmin())
async def student_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(StudentStates.full_name)
    await callback.message.edit_text(
        "👨‍🎓 <b>Student qo'shish</b>\n\nIsm-familiyasini kiriting:",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(StateFilter(StudentStates.full_name), IsAdmin())
async def student_add_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 3:
        await message.answer("Ism juda qisqa. Qaytadan kiriting:")
        return
    await state.update_data(full_name=name)
    await state.set_state(StudentStates.phone)
    await message.answer("📞 Telefon raqamini kiriting (yoki <i>skip</i>):", reply_markup=cancel_kb())


@router.message(StateFilter(StudentStates.phone), IsAdmin())
async def student_add_phone(message: Message, state: FSMContext):
    phone = "" if message.text.strip().lower() in ("skip", "—", "-") else message.text.strip()
    await state.update_data(phone=phone)
    await state.set_state(StudentStates.group)
    async with async_session() as session:
        groups = await group_service.list_groups(session)
    await message.answer(
        "📚 Studentni guruhga biriktiramizmi? Guruhni tanlang:",
        reply_markup=form_group_select_kb(groups),
    )


@router.callback_query(
    F.data.startswith("adm:form:gr:"), StateFilter(StudentStates.group), IsAdmin()
)
async def student_form_group(callback: CallbackQuery, state: FSMContext):
    gid = _split_int(callback.data)
    data = await state.get_data()
    async with async_session() as session:
        student = await student_service.add_student(
            session,
            full_name=data["full_name"],
            phone=data.get("phone", ""),
            group_id=(gid if gid else None),
        )
    await state.clear()
    group_name = "Biriktirilmagan"
    if gid:
        async with async_session() as session:
            group = await group_service.get_group(session, gid)
            group_name = group.name if group else group_name
    await callback.message.edit_text(
        f"✅ <b>Student qo'shildi!</b>\n\n"
        f"👤 {student.full_name}\n"
        f"📞 {student.phone or 'kiritilmagan'}\n"
        f"📚 Guruh: {group_name}",
        reply_markup=student_view_kb(student),
    )
    await callback.answer()


# ------------------------------------------------------------- Ro'yxat
@router.callback_query(F.data == "adm:st:list", IsAdmin())
async def students_list_first(callback: CallbackQuery):
    await _show_students_page(callback, 1)


@router.callback_query(F.data.startswith("adm:st:list:"), IsAdmin())
async def students_list_page(callback: CallbackQuery):
    await _show_students_page(callback, _split_int(callback.data))


async def _show_students_page(callback: CallbackQuery, page: int):
    async with async_session() as session:
        total = await student_service.count_students(session)
        offset, total_pages = paginate(total, page)
        students = await student_service.list_students(session, offset=offset, limit=10)
    await callback.message.edit_text(
        f"🗂 <b>Studentlar ro'yxati</b> (jami: {total})",
        reply_markup=students_list_kb(students, page, total_pages),
    )
    await callback.answer()


# ------------------------------------------------------------- Ko'rish
@router.callback_query(F.data.startswith("adm:st:view:"), IsAdmin())
async def student_view(callback: CallbackQuery):
    student_id = _split_int(callback.data)
    async with async_session() as session:
        student = await student_service.get_student(session, student_id)
        if not student:
            await callback.answer("❌ Student topilmadi")
            return
        paid = await payment_service.payments_sum_for_student(session, student_id)
        text = (
            f"👨‍🎓 <b>{student.full_name}</b>\n"
            f"🆔 ID: {student.id}\n"
            f"📞 Telefon: {student.phone or '—'}\n"
            f"📚 Guruh: {student.group.name if student.group else 'Biriktirilmagan'}\n"
            f"💰 Umumiy to'lov: {format_money(paid)} so'm\n"
            f"⭐️ Coin balans: {student.coin_balance}\n"
            f"📅 Qo'shilgan: {student.created_at.strftime('%d.%m.%Y')}"
        )
        await callback.message.edit_text(text, reply_markup=student_view_kb(student))
    await callback.answer()


# ------------------------------------------------------------- Guruhga biriktirish
@router.callback_query(F.data.startswith("adm:st:assign:"), IsAdmin())
async def student_assign_group(callback: CallbackQuery):
    student_id = _split_int(callback.data)
    async with async_session() as session:
        groups = await group_service.list_groups(session)
    await callback.message.edit_text(
        "📚 Studentni biriktiradigan guruhni tanlang:",
        reply_markup=assign_group_kb(groups, student_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:st:setg:"), IsAdmin())
async def student_set_group(callback: CallbackQuery):
    parts = callback.data.split(":")
    student_id, gid = int(parts[3]), int(parts[4])
    async with async_session() as session:
        student = await student_service.assign_group(session, student_id, gid or None)
        if not student:
            await callback.answer("❌ Student topilmadi")
            return
        group_name = "Biriktirilmagan"
        if gid:
            group = await group_service.get_group(session, gid)
            group_name = group.name if group else group_name
    await callback.message.edit_text(
        f"✅ <b>{student.full_name}</b>\n📚 Guruh: {group_name}",
        reply_markup=student_view_kb(student),
    )
    await callback.answer()


# ------------------------------------------------------------- O'chirish
@router.callback_query(F.data.startswith("adm:st:del:"), IsAdmin())
async def student_confirm_delete(callback: CallbackQuery):
    student_id = _split_int(callback.data)
    await callback.message.edit_text(
        "🗑 <b>Studentni o'chirmoqchimisiz?</b>\n"
        "Uning to'lov va coin tarixi ham o'chiriladi!",
        reply_markup=confirm_kb(f"adm:st:delyes:{student_id}", f"adm:st:view:{student_id}"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:st:delyes:"), IsAdmin())
async def student_do_delete(callback: CallbackQuery):
    student_id = _split_int(callback.data)
    async with async_session() as session:
        ok = await student_service.delete_student(session, student_id)
    if ok:
        await callback.message.edit_text("✅ Student o'chirildi.", reply_markup=student_menu_kb())
    else:
        await callback.message.edit_text("❌ Xatolik yuz berdi.", reply_markup=student_menu_kb())
    await callback.answer()