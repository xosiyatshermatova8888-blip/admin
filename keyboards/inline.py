from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from db.models import Group, Payment, Student, Teacher

CANCEL_DATA = "adm:fsm:cancel"
NOOP_DATA = "adm:noop"


def _row(*buttons: InlineKeyboardButton) -> list[InlineKeyboardButton]:
    return list(buttons)


def _nav(prefix: str, page: int, total_pages: int) -> list[InlineKeyboardButton] | None:
    if total_pages <= 1:
        return None
    row: list[InlineKeyboardButton] = []
    if page > 1:
        row.append(InlineKeyboardButton(text="⬅️ Oldinga", callback_data=f"{prefix}:{page - 1}"))
    row.append(InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data=NOOP_DATA))
    if page < total_pages:
        row.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"{prefix}:{page + 1}"))
    return row


def _finish(builder: InlineKeyboardBuilder) -> InlineKeyboardMarkup:
    return builder.as_markup()


# ------------------------------------------------------------------ Asosiy panel
def admin_panel_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="👨‍🏫 O'qituvchilar", callback_data="adm:te:menu"),
        InlineKeyboardButton(text="👨‍🎓 Studentlar", callback_data="adm:st:menu"),
    )
    kb.row(
        InlineKeyboardButton(text="📚 Guruhlar", callback_data="adm:gr:menu"),
        InlineKeyboardButton(text="💰 To'lovlar", callback_data="adm:pay:sel:1"),
    )
    kb.row(
        InlineKeyboardButton(text="⭐️ Coin tizimi", callback_data="adm:coin:sel:1"),
        InlineKeyboardButton(text="📊 Statistika", callback_data="adm:stats"),
    )
    return _finish(kb)


def main_back_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="🔙 Asosiy menyu", callback_data="adm:m"))
    return _finish(kb)


def cancel_kb(text: str = "❌ Bekor qilish") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text=text, callback_data=CANCEL_DATA))
    return _finish(kb)


# ------------------------------------------------------------------------- O'qituvchilar
def teacher_menu_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="➕ O'qituvchi qo'shish", callback_data="adm:te:add"))
    kb.row(InlineKeyboardButton(text="🗂 O'qituvchilar ro'yxati", callback_data="adm:te:list:1"))
    kb.row(InlineKeyboardButton(text="🔙 Asosiy menyu", callback_data="adm:m"))
    return _finish(kb)


def teachers_list_kb(teachers: list[Teacher], page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for t in teachers:
        kb.row(InlineKeyboardButton(text=f"👨‍🏫 {t.full_name}", callback_data=f"adm:te:view:{t.id}"))
    nav = _nav("adm:te:list", page, total_pages)
    if nav:
        kb.row(*nav)
    kb.row(InlineKeyboardButton(text="➕ Qo'shish", callback_data="adm:te:add"))
    kb.row(InlineKeyboardButton(text="🔙 O'qituvchilar", callback_data="adm:te:menu"))
    return _finish(kb)


def teacher_view_kb(teacher_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"adm:te:del:{teacher_id}"))
    kb.row(InlineKeyboardButton(text="🔙 Ro'yxat", callback_data="adm:te:list:1"))
    return _finish(kb)


def confirm_kb(yes_data: str, no_data: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="✅ Ha, o'chirish", callback_data=yes_data),
        InlineKeyboardButton(text="❌ Yo'q", callback_data=no_data),
    )
    return _finish(kb)


# ------------------------------------------------------------------------- Studentlar
def student_menu_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="➕ Student qo'shish", callback_data="adm:st:add"))
    kb.row(InlineKeyboardButton(text="🗂 Studentlar ro'yxati", callback_data="adm:st:list:1"))
    kb.row(InlineKeyboardButton(text="🔙 Asosiy menyu", callback_data="adm:m"))
    return _finish(kb)


def students_list_kb(students: list[Student], page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in students:
        label = f"👨‍🎓 {s.full_name}"
        if s.group:
            label += f" · {s.group.name}"
        kb.row(InlineKeyboardButton(text=label, callback_data=f"adm:st:view:{s.id}"))
    nav = _nav("adm:st:list", page, total_pages)
    if nav:
        kb.row(*nav)
    kb.row(InlineKeyboardButton(text="➕ Qo'shish", callback_data="adm:st:add"))
    kb.row(InlineKeyboardButton(text="🔙 Studentlar", callback_data="adm:st:menu"))
    return _finish(kb)


def student_view_kb(student: Student) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="📚 Guruh tanlash", callback_data=f"adm:st:assign:{student.id}"),
    )
    kb.row(
        InlineKeyboardButton(text="💰 To'lovlar", callback_data=f"adm:pay:list:{student.id}:1"),
        InlineKeyboardButton(text="⭐️ Coins", callback_data=f"adm:coin:menu:{student.id}"),
    )
    kb.row(InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"adm:st:del:{student.id}"))
    kb.row(InlineKeyboardButton(text="🔙 Ro'yxat", callback_data="adm:st:list:1"))
    return _finish(kb)


def assign_group_kb(groups: list[Group], student_id: int) -> InlineKeyboardMarkup:
    """Studentni guruhga biriktirish (guruhlar ro'yxati)."""
    kb = InlineKeyboardBuilder()
    for g in groups:
        kb.row(
            InlineKeyboardButton(
                text=f"📚 {g.name}",
                callback_data=f"adm:st:setg:{student_id}:{g.id}",
            )
        )
    kb.row(InlineKeyboardButton(text="🚫 Guruhsiz", callback_data=f"adm:st:setg:{student_id}:0"))
    kb.row(InlineKeyboardButton(text="🔙 Ortga", callback_data=f"adm:st:view:{student_id}"))
    return _finish(kb)


def form_group_select_kb(groups: list[Group]) -> InlineKeyboardMarkup:
    """Student qo'shish formasi paytida guruh tanlash."""
    kb = InlineKeyboardBuilder()
    for g in groups:
        kb.row(InlineKeyboardButton(text=f"📚 {g.name}", callback_data=f"adm:form:gr:{g.id}"))
    kb.row(InlineKeyboardButton(text="❌ Guruhsiz qo'shish", callback_data="adm:form:gr:0"))
    return _finish(kb)


# ------------------------------------------------------------------------- Guruhlar
def group_menu_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="➕ Guruh yaratish", callback_data="adm:gr:add"))
    kb.row(InlineKeyboardButton(text="📚 Guruhlar ro'yxati", callback_data="adm:gr:list:1"))
    kb.row(InlineKeyboardButton(text="🔙 Asosiy menyu", callback_data="adm:m"))
    return _finish(kb)


def groups_list_kb(groups: list[tuple[int, str]], page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for gid, name in groups:
        kb.row(InlineKeyboardButton(text=f"📚 {name}", callback_data=f"adm:gr:view:{gid}"))
    nav = _nav("adm:gr:list", page, total_pages)
    if nav:
        kb.row(*nav)
    kb.row(InlineKeyboardButton(text="➕ Yaratish", callback_data="adm:gr:add"))
    kb.row(InlineKeyboardButton(text="🔙 Guruhlar", callback_data="adm:gr:menu"))
    return _finish(kb)


def group_view_kb(group_id: int, students: list[Student] | None = None) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if students:
        for s in students:
            kb.row(
                InlineKeyboardButton(
                    text=f"✖️ {s.full_name}",
                    callback_data=f"adm:gr:remst:{group_id}:{s.id}",
                )
            )
        kb.row(InlineKeyboardButton(text="— — —", callback_data=NOOP_DATA))
    kb.row(
        InlineKeyboardButton(text="👨‍🏫 Teacher", callback_data=f"adm:gr:teacher:{group_id}"),
        InlineKeyboardButton(text="➕ Student", callback_data=f"adm:gr:addst:{group_id}:1"),
    )
    kb.row(InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"adm:gr:del:{group_id}"))
    kb.row(InlineKeyboardButton(text="🔙 Ro'yxat", callback_data="adm:gr:list:1"))
    return _finish(kb)


def teacher_select_kb(teachers: list[Teacher], group_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for t in teachers:
        kb.row(
            InlineKeyboardButton(
                text=f"👨‍🏫 {t.full_name}" + (f" ({t.subject})" if t.subject else ""),
                callback_data=f"adm:gr:setteacher:{group_id}:{t.id}",
            )
        )
    kb.row(InlineKeyboardButton(text="❌ O'qituvchisiz", callback_data=f"adm:gr:setteacher:{group_id}:0"))
    kb.row(InlineKeyboardButton(text="🔙 Ortga", callback_data=f"adm:gr:view:{group_id}"))
    return _finish(kb)


def teacher_form_select_kb(teachers: list[Teacher]) -> InlineKeyboardMarkup:
    """Guruh yaratish formasi paytida o'qituvchi tanlash."""
    kb = InlineKeyboardBuilder()
    for t in teachers:
        kb.row(
            InlineKeyboardButton(
                text=f"👨‍🏫 {t.full_name}" + (f" ({t.subject})" if t.subject else ""),
                callback_data=f"adm:form:gt:{t.id}",
            )
        )
    kb.row(InlineKeyboardButton(text="❌ O'qituvchisiz", callback_data="adm:form:gt:0"))
    return _finish(kb)


def students_select_kb(students: list[Student], group_id: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in students:
        state = ""
        if s.group:
            state = f" · {s.group.name}"
        kb.row(
            InlineKeyboardButton(
                text=f"👨‍🎓 {s.full_name}{state}",
                callback_data=f"adm:gr:setstudent:{group_id}:{s.id}",
            )
        )
    nav = _nav(f"adm:gr:addst:{group_id}", page, total_pages)
    if nav:
        kb.row(*nav)
    kb.row(InlineKeyboardButton(text="🔙 Ortga", callback_data=f"adm:gr:view:{group_id}"))
    return _finish(kb)


# ------------------------------------------------------------------------- Studentlar selectori (To'lov/Coin)
def student_selector_kb(
    choosen_prefix: str,
    students: list[Student],
    page: int,
    total_pages: int,
    back_data: str = "adm:m",
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in students:
        label = f"{s.full_name}"
        if s.group:
            label += f" · {s.group.name}"
        kb.row(InlineKeyboardButton(text=f"👨‍🎓 {label}", callback_data=f"{choosen_prefix}:{s.id}"))
    nav = _nav(f"{choosen_prefix.rsplit(':', 1)[0]}:sel", page, total_pages)
    if nav:
        kb.row(*nav)
    kb.row(InlineKeyboardButton(text="🔙 Asosiy menyu", callback_data=back_data))
    return _finish(kb)


# ------------------------------------------------------------------------- To'lov
def payment_menu_kb(student_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="➕ To'lov qo'shish", callback_data=f"adm:pay:add:{student_id}"))
    kb.row(InlineKeyboardButton(text="📋 To'lovlar tarixi", callback_data=f"adm:pay:list:{student_id}:1"))
    kb.row(InlineKeyboardButton(text="🔙 Ortga", callback_data="adm:pay:sel:1"))
    return _finish(kb)


def payments_list_kb(
    payments: list[Payment],
    page: int,
    total_pages: int,
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for p in payments:
        kb.row(
            InlineKeyboardButton(
                text=f"{p.paid_date} · {p.amount} so'm",
                callback_data=f"adm:pay:del:{p.id}",
            )
        )
    nav = _nav("adm:pay:list", page, total_pages)
    if nav:
        kb.row(*nav)
    kb.row(InlineKeyboardButton(text="🔙 Ortga", callback_data="adm:pay:sel:1"))
    return _finish(kb)


# ------------------------------------------------------------------------- Coins
def coin_menu_kb(student_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="➕ Coin berish", callback_data=f"adm:coin:add:{student_id}"),
        InlineKeyboardButton(text="➖ Coin olish", callback_data=f"adm:coin:rem:{student_id}"),
    )
    kb.row(InlineKeyboardButton(text="📋 Tarix", callback_data=f"adm:coin:list:{student_id}:1"))
    kb.row(InlineKeyboardButton(text="🔙 Ortga", callback_data=f"adm:st:view:{student_id}"))
    return _finish(kb)


def coin_list_kb(transactions: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for tx in transactions:
        sign = "+" if tx.amount >= 0 else ""
        kb.row(
            InlineKeyboardButton(
                text=f"{sign}{tx.amount} ⭐️ {tx.created_at.strftime('%d.%m.%Y') if tx.created_at else ''}",
                callback_data=NOOP_DATA,
            )
        )
    nav = _nav("adm:coin:list", page, total_pages)
    if nav:
        kb.row(*nav)
    kb.row(InlineKeyboardButton(text="🔙 Ortga", callback_data="adm:coin:sel:1"))
    return _finish(kb)


