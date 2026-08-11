from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=6, max_length=200)


class GymSettingsUpdate(BaseModel):
    gym_name: str = Field(min_length=1, max_length=150)


class ClientCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(default="", max_length=100)
    phone: str = Field(default="", max_length=50)
    birth_date: Optional[date] = None
    gender: Literal["male", "female"] = "male"
    note: str = Field(default="", max_length=5000)
    registered_date: date = Field(default_factory=date.today)


class ClientUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(default="", max_length=100)
    phone: str = Field(default="", max_length=50)
    birth_date: Optional[date] = None
    gender: Literal["male", "female"] = "male"
    note: str = Field(default="", max_length=5000)
    registered_date: date | None = None


class MembershipTypeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)
    duration_days: int = Field(ge=1, le=7300)
    price: int = Field(ge=0)
    comment: str = Field(default="", max_length=255)
    is_active: bool = True


class MembershipTypeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)
    duration_days: int = Field(ge=1, le=7300)
    price: int = Field(ge=0)
    comment: str = Field(default="", max_length=255)
    is_active: bool = True


class MembershipCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type_id: int
    start_date: date = Field(default_factory=date.today)
    price: int | None = None
    paid_amount: int = Field(default=0, ge=0)
    note: str = Field(default="", max_length=5000)


class PaymentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: int
    membership_id: Optional[int] = None
    amount: int = Field(gt=0)
    paid_date: date = Field(default_factory=date.today)
    payment_type: Literal["cash", "card", "transfer"] = "cash"
    comment: str = Field(default="", max_length=255)


class PaymentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    membership_id: Optional[int] = None
    amount: int = Field(gt=0)
    paid_date: date
    payment_type: Literal["cash", "card", "transfer"] = "cash"
    comment: str = Field(default="", max_length=255)


class VisitCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: int
    note: str = Field(default="", max_length=255)


class VisitUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exited_at: datetime | None = None
    note: str = Field(default="", max_length=255)

    @field_validator("exited_at", mode="before")
    @classmethod
    def empty_to_none(cls, v):
        return v if v not in ("", None) else None