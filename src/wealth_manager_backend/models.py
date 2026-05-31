from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wealth_manager_backend.database import Base


class TransactionType(StrEnum):
    BUY = "BUY"
    SELL = "SELL"


class ReturnPeriod(StrEnum):
    DAILY = "DAILY"
    MTD = "MTD"
    QTD = "QTD"
    YTD = "YTD"
    ONE_YEAR = "1Y"
    THREE_YEAR = "3Y"
    SINCE_INCEPTION = "SINCE_INCEPTION"


class AccessLevel(StrEnum):
    VIEW = "VIEW"
    EDIT = "EDIT"


class TimeStampedMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class AuthUser(TimeStampedMixin, Base):
    __tablename__ = "auth_users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(254), default="", index=True)
    first_name: Mapped[str] = mapped_column(String(150), default="")
    last_name: Mapped[str] = mapped_column(String(150), default="")
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)

    investment_user: Mapped[Optional["User"]] = relationship(back_populates="auth_user", uselist=False)
    staff_profile: Mapped[Optional["Staff"]] = relationship(back_populates="auth_user", uselist=False)


class User(TimeStampedMixin, Base):
    __tablename__ = "investment_user"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("auth_users.id", ondelete="CASCADE"), unique=True)
    phone: Mapped[str | None] = mapped_column(String(32))

    auth_user: Mapped[AuthUser | None] = relationship(back_populates="investment_user")
    portfolios: Mapped[list["Portfolio"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    addresses: Mapped[list["Address"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    attributes: Mapped[list["UserAttribute"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Address(TimeStampedMixin, Base):
    __tablename__ = "investment_address"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("investment_user.id", ondelete="CASCADE"))
    street: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(100))
    zip_code: Mapped[str] = mapped_column(String(20))
    country: Mapped[str] = mapped_column(String(100))
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="addresses")


class Role(TimeStampedMixin, Base):
    __tablename__ = "investment_role"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    description: Mapped[str | None] = mapped_column(Text)


class Staff(TimeStampedMixin, Base):
    __tablename__ = "investment_staff"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("auth_users.id", ondelete="CASCADE"), unique=True)
    role_id: Mapped[int | None] = mapped_column(ForeignKey("investment_role.id", ondelete="SET NULL"))

    auth_user: Mapped[AuthUser] = relationship(back_populates="staff_profile")
    role: Mapped[Role | None] = relationship()


class UserAttribute(TimeStampedMixin, Base):
    __tablename__ = "investment_userattribute"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("investment_user.id", ondelete="CASCADE"))
    attribute_name: Mapped[str] = mapped_column(String(128))
    attribute_value: Mapped[str | None] = mapped_column(Text)

    user: Mapped[User] = relationship(back_populates="attributes")


class Instrument(TimeStampedMixin, Base):
    __tablename__ = "instruments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    asset_class: Mapped[str | None] = mapped_column(String(64))

    instrument_ids: Mapped[list["InstrumentId"]] = relationship(back_populates="instrument", cascade="all, delete-orphan")
    prices: Mapped[list["InstrumentPrice"]] = relationship(back_populates="instrument", cascade="all, delete-orphan")
    returns: Mapped[list["InstrumentReturn"]] = relationship(back_populates="instrument", cascade="all, delete-orphan")


class InstrumentId(TimeStampedMixin, Base):
    __tablename__ = "instrument_ids"
    __table_args__ = (UniqueConstraint("instrument_id", "IDType", "IDValue", name="uniq_instrument_id_type_value"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"))
    id_type: Mapped[str] = mapped_column("IDType", String(64))
    id_value: Mapped[str] = mapped_column("IDValue", String(128))

    instrument: Mapped[Instrument] = relationship(back_populates="instrument_ids")


class Portfolio(TimeStampedMixin, Base):
    __tablename__ = "portfolios"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("investment_user.id", ondelete="CASCADE"))
    portfolio_name: Mapped[str] = mapped_column(String(255))
    creation_date: Mapped[date] = mapped_column(Date)

    user: Mapped[User] = relationship(back_populates="portfolios")
    shared_access: Mapped[list["PortfolioAccess"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")
    attributes: Mapped[list["PortfolioAttribute"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")
    positions: Mapped[list["Position"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")
    nav_series: Mapped[list["PortfolioNav"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")
    return_snapshots: Mapped[list["PortfolioReturnSnapshot"]] = relationship(
        back_populates="portfolio", cascade="all, delete-orphan"
    )


class PortfolioAccess(TimeStampedMixin, Base):
    __tablename__ = "portfolio_access"
    __table_args__ = (UniqueConstraint("portfolio_id", "user_id", name="uniq_portfolio_shared_user"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("investment_user.id", ondelete="CASCADE"))
    access_level: Mapped[AccessLevel] = mapped_column(String(8), default=AccessLevel.VIEW)

    portfolio: Mapped[Portfolio] = relationship(back_populates="shared_access")
    user: Mapped[User] = relationship()


class PortfolioAttribute(TimeStampedMixin, Base):
    __tablename__ = "portfolio_attributes"

    id: Mapped[int] = mapped_column(primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"))
    attribute_name: Mapped[str] = mapped_column(String(128))
    attribute_value: Mapped[str | None] = mapped_column(Text)

    portfolio: Mapped[Portfolio] = relationship(back_populates="attributes")


class Transaction(TimeStampedMixin, Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    asof_date: Mapped[date] = mapped_column(Date)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"))
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"))
    lot_id: Mapped[int] = mapped_column()
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 6))
    price: Mapped[Decimal] = mapped_column(Numeric(20, 6))
    transaction_type: Mapped[TransactionType] = mapped_column(String(8))

    portfolio: Mapped[Portfolio] = relationship(back_populates="transactions")
    instrument: Mapped[Instrument] = relationship()
    attributes: Mapped[list["TransactionAttribute"]] = relationship(back_populates="transaction", cascade="all, delete-orphan")


class TransactionAttribute(TimeStampedMixin, Base):
    __tablename__ = "transaction_attributes"

    id: Mapped[int] = mapped_column(primary_key=True)
    transaction_id: Mapped[int] = mapped_column(ForeignKey("transactions.id", ondelete="CASCADE"))
    attribute_name: Mapped[str] = mapped_column(String(128))
    attribute_value: Mapped[str | None] = mapped_column(Text)

    transaction: Mapped[Transaction] = relationship(back_populates="attributes")


class Position(TimeStampedMixin, Base):
    __tablename__ = "positions"
    __table_args__ = (UniqueConstraint("portfolio_id", "instrument_id", "lot_id", "start_date", name="uniq_position_lot_start"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"))
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"))
    lot_id: Mapped[int] = mapped_column()
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 6))

    portfolio: Mapped[Portfolio] = relationship(back_populates="positions")
    instrument: Mapped[Instrument] = relationship()


class InstrumentPrice(Base):
    __tablename__ = "instrument_prices"
    __table_args__ = (UniqueConstraint("instrument_id", "asof_date", name="uniq_instrument_asof_price"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    asof_date: Mapped[date] = mapped_column(Date)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"))
    price: Mapped[Decimal] = mapped_column(Numeric(20, 6))

    instrument: Mapped[Instrument] = relationship(back_populates="prices")


class InstrumentReturn(Base):
    __tablename__ = "instrument_returns"
    __table_args__ = (UniqueConstraint("instrument_id", "asof_date", name="uniq_instrument_asof_return"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    asof_date: Mapped[date] = mapped_column(Date)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id", ondelete="CASCADE"))
    daily_return: Mapped[Decimal] = mapped_column(Numeric(20, 10))

    instrument: Mapped[Instrument] = relationship(back_populates="returns")


class PortfolioNav(Base):
    __tablename__ = "portfolio_nav"
    __table_args__ = (UniqueConstraint("portfolio_id", "asof_date", name="uniq_portfolio_asof_nav"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    asof_date: Mapped[date] = mapped_column(Date)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"))
    nav: Mapped[Decimal] = mapped_column(Numeric(20, 6))

    portfolio: Mapped[Portfolio] = relationship(back_populates="nav_series")


class PortfolioReturnSnapshot(Base):
    __tablename__ = "portfolio_return_snapshots"
    __table_args__ = (
        UniqueConstraint("portfolio_id", "asof_date", "period", name="uniq_portfolio_return_snapshot_period"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    asof_date: Mapped[date] = mapped_column(Date)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"))
    period: Mapped[ReturnPeriod] = mapped_column(String(32), default=ReturnPeriod.DAILY)
    start_value: Mapped[Decimal] = mapped_column(Numeric(20, 6))
    end_value: Mapped[Decimal] = mapped_column(Numeric(20, 6))
    net_cash_flow: Mapped[Decimal] = mapped_column(Numeric(20, 6), default=Decimal("0"))
    simple_return: Mapped[Decimal | None] = mapped_column(Numeric(20, 10))

    portfolio: Mapped[Portfolio] = relationship(back_populates="return_snapshots")
