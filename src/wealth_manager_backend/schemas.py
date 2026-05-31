from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from wealth_manager_backend.models import AccessLevel, ReturnPeriod, TransactionType


class OrmModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AuthUserBase(BaseModel):
    username: str = Field(max_length=150)
    email: EmailStr | str = ""
    first_name: str = ""
    last_name: str = ""
    is_superuser: bool = False


class AuthUserCreate(AuthUserBase):
    password: str = Field(min_length=8)


class AuthUserUpdate(BaseModel):
    username: str | None = Field(default=None, max_length=150)
    email: EmailStr | str | None = None
    first_name: str | None = None
    last_name: str | None = None
    password: str | None = Field(default=None, min_length=8)
    is_superuser: bool | None = None


class AuthUserRead(AuthUserBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access: str
    refresh: str | None = None
    token_type: str = "bearer"


class RegisterRequest(BaseModel):
    username: str = Field(max_length=150)
    email: EmailStr | str = ""
    password: str = Field(min_length=8)
    first_name: str = ""
    last_name: str = ""
    phone: str | None = Field(default=None, max_length=32)


class ForgotPasswordRequest(BaseModel):
    username: str | None = None
    email: EmailStr | str | None = None


class ResetPasswordRequest(BaseModel):
    uid: str
    token: str
    new_password: str = Field(min_length=8)


class UserBase(BaseModel):
    user_id: int | None = None
    phone: str | None = Field(default=None, max_length=32)


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    user_id: int | None = None
    phone: str | None = Field(default=None, max_length=32)


class UserRead(UserBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class AddressBase(BaseModel):
    user_id: int
    street: str
    city: str
    state: str
    zip_code: str
    country: str
    is_default: bool = False


class AddressCreate(AddressBase):
    pass


class AddressUpdate(BaseModel):
    user_id: int | None = None
    street: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    country: str | None = None
    is_default: bool | None = None


class AddressRead(AddressBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class RoleBase(BaseModel):
    name: str
    description: str | None = None


class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class RoleRead(RoleBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class StaffBase(BaseModel):
    user_id: int
    role_id: int | None = None


class StaffCreate(StaffBase):
    pass


class StaffUpdate(BaseModel):
    user_id: int | None = None
    role_id: int | None = None


class StaffRead(StaffBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class AttributeBase(BaseModel):
    attribute_name: str
    attribute_value: str | None = None


class UserAttributeCreate(AttributeBase):
    user_id: int


class UserAttributeUpdate(BaseModel):
    user_id: int | None = None
    attribute_name: str | None = None
    attribute_value: str | None = None


class UserAttributeRead(UserAttributeCreate, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class InstrumentBase(BaseModel):
    name: str
    asset_class: str | None = None


class InstrumentCreate(InstrumentBase):
    pass


class InstrumentUpdate(BaseModel):
    name: str | None = None
    asset_class: str | None = None


class InstrumentRead(InstrumentBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class InstrumentIdBase(BaseModel):
    instrument_id: int
    id_type: str
    id_value: str


class InstrumentIdCreate(InstrumentIdBase):
    pass


class InstrumentIdUpdate(BaseModel):
    instrument_id: int | None = None
    id_type: str | None = None
    id_value: str | None = None


class InstrumentIdRead(InstrumentIdBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class PortfolioBase(BaseModel):
    user_id: int
    portfolio_name: str
    creation_date: date


class PortfolioCreate(PortfolioBase):
    pass


class PortfolioUpdate(BaseModel):
    user_id: int | None = None
    portfolio_name: str | None = None
    creation_date: date | None = None


class PortfolioRead(PortfolioBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class PortfolioAccessBase(BaseModel):
    portfolio_id: int
    user_id: int
    access_level: AccessLevel = AccessLevel.VIEW


class PortfolioAccessCreate(PortfolioAccessBase):
    pass


class PortfolioAccessUpdate(BaseModel):
    portfolio_id: int | None = None
    user_id: int | None = None
    access_level: AccessLevel | None = None


class PortfolioAccessRead(PortfolioAccessBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class PortfolioAttributeCreate(AttributeBase):
    portfolio_id: int


class PortfolioAttributeUpdate(BaseModel):
    portfolio_id: int | None = None
    attribute_name: str | None = None
    attribute_value: str | None = None


class PortfolioAttributeRead(PortfolioAttributeCreate, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class TransactionBase(BaseModel):
    asof_date: date
    portfolio_id: int
    instrument_id: int
    lot_id: int
    quantity: Decimal = Field(gt=Decimal("0"))
    price: Decimal = Field(ge=Decimal("0"))
    transaction_type: TransactionType


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    asof_date: date | None = None
    portfolio_id: int | None = None
    instrument_id: int | None = None
    lot_id: int | None = None
    quantity: Decimal | None = Field(default=None, gt=Decimal("0"))
    price: Decimal | None = Field(default=None, ge=Decimal("0"))
    transaction_type: TransactionType | None = None


class TransactionRead(TransactionBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class TransactionAttributeCreate(AttributeBase):
    transaction_id: int


class TransactionAttributeUpdate(BaseModel):
    transaction_id: int | None = None
    attribute_name: str | None = None
    attribute_value: str | None = None


class TransactionAttributeRead(TransactionAttributeCreate, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class PositionBase(BaseModel):
    portfolio_id: int
    instrument_id: int
    lot_id: int
    start_date: date
    end_date: date | None = None
    quantity: Decimal = Field(ge=Decimal("0"))


class PositionCreate(PositionBase):
    pass


class PositionUpdate(BaseModel):
    portfolio_id: int | None = None
    instrument_id: int | None = None
    lot_id: int | None = None
    start_date: date | None = None
    end_date: date | None = None
    quantity: Decimal | None = Field(default=None, ge=Decimal("0"))


class PositionRead(PositionBase, OrmModel):
    id: int
    created_at: datetime
    updated_at: datetime


class InstrumentPriceBase(BaseModel):
    asof_date: date
    instrument_id: int
    price: Decimal = Field(ge=Decimal("0"))


class InstrumentPriceCreate(InstrumentPriceBase):
    pass


class InstrumentPriceUpdate(BaseModel):
    asof_date: date | None = None
    instrument_id: int | None = None
    price: Decimal | None = Field(default=None, ge=Decimal("0"))


class InstrumentPriceRead(InstrumentPriceBase, OrmModel):
    id: int
    created_at: datetime


class InstrumentReturnBase(BaseModel):
    asof_date: date
    instrument_id: int
    daily_return: Decimal


class InstrumentReturnCreate(InstrumentReturnBase):
    pass


class InstrumentReturnUpdate(BaseModel):
    asof_date: date | None = None
    instrument_id: int | None = None
    daily_return: Decimal | None = None


class InstrumentReturnRead(InstrumentReturnBase, OrmModel):
    id: int
    created_at: datetime


class PortfolioNavBase(BaseModel):
    asof_date: date
    portfolio_id: int
    nav: Decimal


class PortfolioNavCreate(PortfolioNavBase):
    pass


class PortfolioNavUpdate(BaseModel):
    asof_date: date | None = None
    portfolio_id: int | None = None
    nav: Decimal | None = None


class PortfolioNavRead(PortfolioNavBase, OrmModel):
    id: int
    created_at: datetime


class PortfolioReturnSnapshotBase(BaseModel):
    asof_date: date
    portfolio_id: int
    period: ReturnPeriod = ReturnPeriod.DAILY
    start_value: Decimal = Field(ge=Decimal("0"))
    end_value: Decimal = Field(ge=Decimal("0"))
    net_cash_flow: Decimal = Decimal("0")
    simple_return: Decimal | None = None


class PortfolioReturnSnapshotCreate(PortfolioReturnSnapshotBase):
    pass


class PortfolioReturnSnapshotUpdate(BaseModel):
    asof_date: date | None = None
    portfolio_id: int | None = None
    period: ReturnPeriod | None = None
    start_value: Decimal | None = Field(default=None, ge=Decimal("0"))
    end_value: Decimal | None = Field(default=None, ge=Decimal("0"))
    net_cash_flow: Decimal | None = None
    simple_return: Decimal | None = None


class PortfolioReturnSnapshotRead(PortfolioReturnSnapshotBase, OrmModel):
    id: int
    created_at: datetime


class DateRangeRequest(BaseModel):
    start_date: date
    end_date: date


class MessageResponse(BaseModel):
    message: str


JsonDict = dict[str, Any]
