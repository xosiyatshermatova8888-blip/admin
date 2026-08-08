from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from db.session import async_session
from keyboards.inline import (
    cancel_kb,
    confirm_kb,
    group_menu_kb,
    group_view_kb,
    groups_list_kb,
    students_select_kb,
    teacher_form_select_kb,
    teacher_select_kb,
)
from services import group_service, student_service, teacher_service
from states.admin_states import GroupStates
from utils.helpers import paginate
from . import IsAdmin

router = Router(name="admin_groups")

GROUP_MENU_TEXT = "📚 <b>Guruhlar bo'limi</b>\n\nAmallardan birini tanlang:"


def _split_int(data: str) -> int:
    return int(data.rsplit(":", 1)[-1])


@router.callback_query(F.data == "adm:gr:menu", IsAdmin())
async def group_menu(callback: CallbackQuery):
    await callback.message.edit_text(GROUP_MENU_TEXT, reply_markup=group_menu_kb())
    await callback.answer()


# ------------------------------------------------------------- Yaratish (FSM)
@router.callback_query(F.data == "adm:gr:add", IsAdmin())
async def group_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(GroupStates.name)
    await callback.message.edit_text(
        "📚 <b>Guruh yaratish</b>\n\nGuruh nomini kiriting (masalan: Ingliz tili A1):",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(StateFilter(GroupStates.name), IsAdmin())
async def group_add_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Guruh nomi juda qisqa. Qaytadan kiriting:")
        return
    await state.update_data(name=name)
    await state.set_state(GroupStates.teacher)
    async with async_session() as session:
        teachers = await teacher_service.list_teachers(session)
    await message.answer(
        "👨‍🏫 Guruhga o'qituvchi biriktiramizmi?",
        reply_markup=teacher_form_select_kb(teachers),
    )


@router.callback_query(
    F.data.startswith("adm:form:gt:"), StateFilter(GroupStates.teacher), IsAdmin()
)
async def group_form_teacher(callback: CallbackQuery, state: FSMContext):
    teacher_id = _split_int(callback.data)
    data = await state.get_data()
    async with async_session() as session:
        group = await group_service.add_group(
            session,
            name=data["name"],
            teacher_id=(teacher_id if teacher_id else None),
        )
    await state.clear()
    await callback.message.edit_text(
        f"✅ <b>Guruh yaratildi!</b>\n📚 {group.name}",
        reply_markup=group_menu_kb(),
    )
    await callback.answer()


# ------------------------------------------------------------- Ro'yxat
@router.callback_query(F.data == "adm:gr:list", IsAdmin())
async def groups_list_first(callback: CallbackQuery):
    await _show_groups_page(callback, 1)


@router.callback_query(F.data.startswith("adm:gr:list:"), IsAdmin())
async def groups_list_page(callback: CallbackQuery):
    await _show_groups_page(callback, _split_int(callback.data))


async def _show_groups_page(callback: CallbackQuery, page: int):
    async with async_session() as session:
        total = await group_service.count_groups(session)
        offset, total_pages = paginate(total, page)
        groups = await group_service.list_groups(session, offset=offset, limit=10)
        items = [(g.id, g.name) for g in groups]
    await callback.message.edit_text(
        f"🗂 <b>Guruhlar ro'yxati</b> (jami: {total})",
        reply_markup=groups_list_kb(items, page, total_pages),
    )
    await callback.answer()


# ------------------------------------------------------------- Ko'rish
async def _render_group_view(callback: CallbackQuery, group_id: int):
    async with async_session() as session:
        group = await group_service.get_group(session, group_id)
        if not group:
            await callback.answer("❌ Guruh topilmadi")
            return
        teacher_name = group.teacher.full_name if group.teacher else "Biriktirilmagan"
        text = (
            f"📚 <b>{group.name}</b>\n"
            f"🆔 ID: {group.id}\n"
            f"👨‍🏫 O'qituvchi: {teacher_name}\n"
            f"👨‍🎓 Studentlar soni: {len(group.students)}\n\n"
        )
        if group.students:
            text += "Studentlarni olib tashlash uchun bosing:\n"
        else:
            text += "Guruhda studentlar hali yo'q."
        await callback.message.edit_text(
            text, reply_markup=group_view_kb(group.id, group.students)
        )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:gr:view:"), IsAdmin())
async def group_view(callback: CallbackQuery):
    await _render_group_view(callback, _split_int(callback.data))


# ------------------------------------------------------------- Teacher biriktirish
@router.callback_query(F.data.startswith("adm:gr:teacher:"), IsAdmin())
async def group_teacher_select(callback: CallbackQuery):
    group_id = _split_int(callback.data)
    async with async_session() as session:
        teachers = await teacher_service.list_teachers(session)
    await callback.message.edit_text(
        "👨‍🏫 O'qituvchini tanlang:",
        reply_markup=teacher_select_kb(teachers, group_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:gr:setteacher:"), IsAdmin())
async def group_set_teacher(callback: CallbackQuery):
    parts = callback.data.split(":")
    group_id, teacher_id = int(parts[3]), int(parts[4])
    async with async_session() as session:
        await group_service.set_teacher(session, group_id, teacher_id or None)
    await _render_group_view(callback, group_id)


# ------------------------------------------------------------- Student qo'shish
@router.callback_query(F.data.startswith("adm:gr:addst:"), IsAdmin())
async def group_students_select(callback: CallbackQuery):
    parts = callback.data.split(":")
    group_id, page = int(parts[3]), int(parts[4])
    async with async_session() as session:
        total = await student_service.count_students(session)
        offset, total_pages = paginate(total, page)
        students = await student_service.list_students(session, offset=offset, limit=10)
    await callback.message.edit_text(
        "👨‍🎓 Guruhga qo'shiladigan studentni tanlang:",
        reply_markup=students_select_kb(students, group_id, page, total_pages),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:gr:setstudent:"), IsAdmin())
async def group_set_student(callback: CallbackQuery):
    parts = callback.data.split(":")
    group_id, student_id = int(parts[3]), int(parts[4])
    async with async_session() as session:
        student = await group_service.add_student_to_group(session, group_id, student_id)
        if not student:
            await callback.answer("❌ Student topilmadi")
            return
    await _render_group_view(callback, group_id)


@router.callback_query(F.data.startswith("adm:gr:remst:"), IsAdmin())
async def group_remove_student(callback: CallbackQuery):
    parts = callback.data.split(":")
    group_id, student_id = int(parts[3]), int(parts[4])
    async with async_session() as session:
        await group_service.remove_student_from_group(session, group_id, student_id)
    await _render_group_view(callback, group_id)


# ------------------------------------------------------------- O'chirish
@router.callback_query(F.data.startswith("adm:gr:del:"), IsAdmin())
async def group_confirm_delete(callback: CallbackQuery):
    group_id = _split_int(callback.data)
    await callback.message.edit_text(
        "🗑 <b>Guruhni o'chirmoqchimisiz?</b>\n"
        "Studentlar guruhdan bo'shatiladi, lekin o'chirilmaydi!",
        reply_markup=confirm_kb(f"adm:gr:delyes:{group_id}", f"adm:gr:view:{group_id}"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:gr:delyes:"), IsAdmin())
async def group_do_delete(callback: CallbackQuery):
    group_id = _split_int(callback.data)
    async with async_session() as session:
        ok = await group_service.delete_group(session, group_id)
    if ok:
        await callback.message.edit_text("✅ Guruh o'chirildi.", reply_markup=group_menu_kb())
    else:
        await callback.message.edit_text("❌ Xatolik yuz berdi.", reply_markup=group_menu_kb())
    await callback.answer()