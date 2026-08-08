from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from db.session import async_session
from keyboards.inline import (
    cancel_kb,
    confirm_kb,
    teacher_menu_kb,
    teacher_view_kb,
    teachers_list_kb,
)
from services import teacher_service
from states.admin_states import TeacherStates
from utils.helpers import paginate
from . import IsAdmin

router = Router(name="admin_teachers")

TEACHER_MENU_TEXT = "👨‍🏫 <b>O'qituvchilar bo'limi</b>\n\nAmallardan birini tanlang:"


def _split_data(data: str) -> int:
    return int(data.rsplit(":", 1)[-1])


@router.callback_query(F.data == "adm:te:menu", IsAdmin())
async def teacher_menu(callback: CallbackQuery):
    await callback.message.edit_text(TEACHER_MENU_TEXT, reply_markup=teacher_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "adm:te:add", IsAdmin())
async def teacher_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(TeacherStates.full_name)
    await callback.message.edit_text(
        "👨‍🏫 <b>O'qituvchi qo'shish</b>\n\nIsm-familiyasini kiriting:",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(StateFilter(TeacherStates.full_name), IsAdmin())
async def teacher_add_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 3:
        await message.answer("Ism juda qisqa. Qaytadan kiriting:")
        return
    await state.update_data(full_name=name)
    await state.set_state(TeacherStates.phone)
    await message.answer("📞 Telefon raqamini kiriting (yoki <i>skip</i>):", reply_markup=cancel_kb())


@router.message(StateFilter(TeacherStates.phone), IsAdmin())
async def teacher_add_phone(message: Message, state: FSMContext):
    phone = "" if message.text.strip().lower() in ("skip", "—", "-") else message.text.strip()
    await state.update_data(phone=phone)
    await state.set_state(TeacherStates.subject)
    await message.answer("📚 Qaysi fandan dars beradi? (yoki <i>skip</i>):", reply_markup=cancel_kb())


@router.message(StateFilter(TeacherStates.subject), IsAdmin())
async def teacher_add_subject(message: Message, state: FSMContext):
    subject = "" if message.text.strip().lower() in ("skip", "—", "-") else message.text.strip()
    data = await state.get_data()
    async with async_session() as session:
        teacher = await teacher_service.add_teacher(
            session,
            full_name=data["full_name"],
            phone=data.get("phone", ""),
            subject=subject,
        )
    await state.clear()
    await message.answer(
        f"✅ <b>O'qituvchi qo'shildi!</b>\n\n"
        f"👤 {teacher.full_name}\n"
        f"📞 {teacher.phone or 'kiritilmagan'}\n"
        f"📚 {teacher.subject or 'kiritilmagan'}",
        reply_markup=teacher_menu_kb(),
    )


@router.callback_query(F.data == "adm:te:list", IsAdmin())
async def teachers_list_first(callback: CallbackQuery):
    await _show_teachers_page(callback, 1)


@router.callback_query(F.data.startswith("adm:te:list:"), IsAdmin())
async def teachers_list_page(callback: CallbackQuery):
    page = _split_data(callback.data)
    await _show_teachers_page(callback, page)


async def _show_teachers_page(callback: CallbackQuery, page: int):
    async with async_session() as session:
        total = await teacher_service.count_teachers(session)
        offset, total_pages = paginate(total, page)
        teachers = await teacher_service.list_teachers(session, offset=offset, limit=10)
    await callback.message.edit_text(
        f"🗂 <b>O'qituvchilar ro'yxati</b> (jami: {total})",
        reply_markup=teachers_list_kb(teachers, page, total_pages),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:te:view:"), IsAdmin())
async def teacher_view(callback: CallbackQuery):
    teacher_id = _split_data(callback.data)
    async with async_session() as session:
        teacher = await teacher_service.get_teacher(session, teacher_id)
        if not teacher:
            await callback.answer("❌ O'qituvchi topilmadi")
            return
        text = (
            f"👨‍🏫 <b>{teacher.full_name}</b>\n"
            f"🆔 ID: {teacher.id}\n"
            f"📞 Telefon: {teacher.phone or '—'}\n"
            f"📚 Fan: {teacher.subject or '—'}\n"
            f"👥 Guruhlar soni: {len(teacher.groups)}\n"
            f"📅 Qo'shilgan: {teacher.created_at.strftime('%d.%m.%Y')}"
        )
        await callback.message.edit_text(text, reply_markup=teacher_view_kb(teacher.id))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:te:del:"), IsAdmin())
async def teacher_confirm_delete(callback: CallbackQuery):
    teacher_id = _split_data(callback.data)
    await callback.message.edit_text(
        "🗑 <b>O'qituvchini o'chirmoqchimisiz?</b>\nBu amal qaytarilmaydi!",
        reply_markup=confirm_kb(f"adm:te:delyes:{teacher_id}", f"adm:te:view:{teacher_id}"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:te:delyes:"), IsAdmin())
async def teacher_do_delete(callback: CallbackQuery):
    teacher_id = _split_data(callback.data)
    async with async_session() as session:
        ok = await teacher_service.delete_teacher(session, teacher_id)
    if ok:
        await callback.message.edit_text("✅ O'qituvchi o'chirildi.", reply_markup=teacher_menu_kb())
    else:
        await callback.message.edit_text("❌ Xatolik yuz berdi.", reply_markup=teacher_menu_kb())
    await callback.answer()