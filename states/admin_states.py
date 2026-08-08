from aiogram.fsm.state import State, StatesGroup


class TeacherStates(StatesGroup):
    full_name = State()
    phone = State()
    subject = State()


class StudentStates(StatesGroup):
    full_name = State()
    phone = State()
    group = State()


class GroupStates(StatesGroup):
    name = State()
    teacher = State()


class PaymentStates(StatesGroup):
    amount = State()
    comment = State()


class CoinAddStates(StatesGroup):
    amount = State()
    reason = State()


class CoinRemoveStates(StatesGroup):
    amount = State()
    reason = State()