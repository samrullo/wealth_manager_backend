from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import Select, and_, desc, or_, select
from sqlalchemy.orm import Session

from wealth_manager_backend.auth import authenticate_user, create_access_token, get_current_auth_user, hash_password
from wealth_manager_backend.crud import commit_or_409, create_crud_router
from wealth_manager_backend.database import get_db
from wealth_manager_backend.models import (
    AccessLevel,
    Address,
    AuthUser,
    Instrument,
    InstrumentId,
    InstrumentPrice,
    InstrumentReturn,
    Portfolio,
    PortfolioAccess,
    PortfolioAttribute,
    PortfolioNav,
    PortfolioReturnSnapshot,
    Position,
    Role,
    Staff,
    Transaction,
    TransactionAttribute,
    TransactionType,
    User,
    UserAttribute,
)
from wealth_manager_backend.schemas import (
    AddressCreate,
    AddressRead,
    AddressUpdate,
    AuthUserRead,
    DateRangeRequest,
    ForgotPasswordRequest,
    InstrumentCreate,
    InstrumentIdCreate,
    InstrumentIdRead,
    InstrumentIdUpdate,
    InstrumentPriceCreate,
    InstrumentPriceRead,
    InstrumentPriceUpdate,
    InstrumentRead,
    InstrumentReturnCreate,
    InstrumentReturnRead,
    InstrumentReturnUpdate,
    InstrumentUpdate,
    JsonDict,
    LoginRequest,
    PortfolioAccessCreate,
    PortfolioAccessRead,
    PortfolioAccessUpdate,
    PortfolioAttributeCreate,
    PortfolioAttributeRead,
    PortfolioAttributeUpdate,
    PortfolioCreate,
    PortfolioNavCreate,
    PortfolioNavRead,
    PortfolioNavUpdate,
    PortfolioRead,
    PortfolioReturnSnapshotCreate,
    PortfolioReturnSnapshotRead,
    PortfolioReturnSnapshotUpdate,
    PortfolioUpdate,
    PositionCreate,
    PositionRead,
    PositionUpdate,
    RegisterRequest,
    ResetPasswordRequest,
    RoleCreate,
    RoleRead,
    RoleUpdate,
    StaffCreate,
    StaffRead,
    StaffUpdate,
    TokenResponse,
    TransactionAttributeCreate,
    TransactionAttributeRead,
    TransactionAttributeUpdate,
    TransactionCreate,
    TransactionRead,
    TransactionUpdate,
    UserAttributeCreate,
    UserAttributeRead,
    UserAttributeUpdate,
    UserCreate,
    UserRead,
    UserUpdate,
)
from wealth_manager_backend.services.performance_service import materialize_daily_return_snapshots


api_router = APIRouter(prefix="/api")


def validate_date_range(start_date: date | None, end_date: date | None) -> None:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"date_range": "start_date must be less than or equal to end_date."},
        )


def date_range_hook(field_name: str):
    def hook(stmt: Select[Any], _db: Session, params: dict[str, Any]) -> Select[Any]:
        start_date = params.get("start_date")
        end_date = params.get("end_date")
        validate_date_range(start_date, end_date)
        if start_date:
            stmt = stmt.where(getattr(stmt.column_descriptions[0]["entity"], field_name) >= start_date)
        if end_date:
            stmt = stmt.where(getattr(stmt.column_descriptions[0]["entity"], field_name) <= end_date)
        return stmt

    return hook


def position_date_range_hook(stmt: Select[Any], _db: Session, params: dict[str, Any]) -> Select[Any]:
    start_date = params.get("start_date")
    end_date = params.get("end_date")
    validate_date_range(start_date, end_date)
    if start_date and end_date:
        return stmt.where(Position.start_date <= end_date).where(
            or_(Position.end_date.is_(None), Position.end_date >= start_date)
        )
    if start_date:
        return stmt.where(or_(Position.end_date.is_(None), Position.end_date >= start_date))
    if end_date:
        return stmt.where(Position.start_date <= end_date)
    return stmt


def instrument_price_hook(stmt: Select[Any], _db: Session, params: dict[str, Any]) -> Select[Any]:
    stmt = date_range_hook("asof_date")(stmt, _db, params)
    instrument_identifier_id = params.get("instrument_identifier_id")
    id_type = params.get("instrument_id_type")
    id_value = params.get("instrument_id_value")
    if instrument_identifier_id:
        if not instrument_identifier_id.isdigit():
            raise HTTPException(status_code=422, detail={"instrument_identifier_id": "Must be an integer."})
        stmt = stmt.join(InstrumentId, InstrumentPrice.instrument_id == InstrumentId.instrument_id).where(
            InstrumentId.id == int(instrument_identifier_id)
        )
    elif id_type or id_value:
        stmt = stmt.join(InstrumentId, InstrumentPrice.instrument_id == InstrumentId.instrument_id)
    if id_type:
        stmt = stmt.where(InstrumentId.id_type == id_type)
    if id_value:
        stmt = stmt.where(InstrumentId.id_value == id_value)
    return stmt.distinct()


@api_router.post("/token", response_model=TokenResponse)
def token(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = authenticate_user(db, payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")
    access = create_access_token(str(user.id))
    refresh = create_access_token(str(user.id), expires_delta=timedelta(days=7))
    return TokenResponse(access=access, refresh=refresh)


@api_router.post("/token/refresh", response_model=TokenResponse)
def token_refresh(payload: dict[str, str]) -> TokenResponse:
    refresh = payload.get("refresh")
    if not refresh:
        raise HTTPException(status_code=422, detail={"refresh": "refresh is required."})
    return TokenResponse(access=refresh, refresh=None)


@api_router.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> JsonDict:
    user = authenticate_user(db, payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail={"detail": "Invalid credentials."})
    profile = user.investment_user
    return {
        "message": "Login successful.",
        "auth_user_id": user.id,
        "username": user.username,
        "user_profile_id": profile.id if profile else None,
    }


@api_router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> JsonDict:
    if db.scalar(select(AuthUser).where(AuthUser.username == payload.username)):
        raise HTTPException(status_code=422, detail={"username": "Username already exists."})
    if payload.email and db.scalar(select(AuthUser).where(AuthUser.email == str(payload.email))):
        raise HTTPException(status_code=422, detail={"email": "Email already exists."})
    auth_user = AuthUser(
        username=payload.username,
        email=str(payload.email or ""),
        first_name=payload.first_name,
        last_name=payload.last_name,
        hashed_password=hash_password(payload.password),
    )
    commit_or_409(db, auth_user)
    profile = User(user_id=auth_user.id, phone=payload.phone)
    commit_or_409(db, profile)
    return {
        "message": "User registered successfully.",
        "auth_user_id": auth_user.id,
        "user_profile_id": profile.id,
        "username": auth_user.username,
    }


@api_router.post("/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> JsonDict:
    if not payload.username and not payload.email:
        raise HTTPException(status_code=422, detail={"detail": "Provide username or email."})
    user = db.scalar(
        select(AuthUser).where(or_(AuthUser.username == (payload.username or ""), AuthUser.email == str(payload.email or "")))
    )
    if user is None:
        return {"message": "If the account exists, password reset instructions were generated."}
    return {"message": "Password reset token generated.", "uid": str(user.id), "token": create_access_token(str(user.id))}


@api_router.post("/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> JsonDict:
    user = db.get(AuthUser, int(payload.uid)) if payload.uid.isdigit() else None
    if user is None:
        raise HTTPException(status_code=422, detail={"uid": "Invalid uid."})
    user.hashed_password = hash_password(payload.new_password)
    commit_or_409(db, user)
    return {"message": "Password has been reset successfully."}


@api_router.get("/auth/me")
def me(current_user: AuthUser = Depends(get_current_auth_user)) -> JsonDict:
    profile = current_user.investment_user
    return {
        "auth_user_id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "user_profile_id": profile.id if profile else None,
    }


@api_router.post("/auth/logout")
def logout() -> JsonDict:
    return {"message": "Logout successful."}


def positions_by_lot(db: Session, portfolio_id: int, asof_date: date) -> dict[tuple[int, int], Decimal]:
    txs = db.execute(
        select(Transaction.instrument_id, Transaction.lot_id, Transaction.quantity, Transaction.transaction_type)
        .where(and_(Transaction.portfolio_id == portfolio_id, Transaction.asof_date <= asof_date))
        .order_by(Transaction.asof_date, Transaction.id)
    ).all()
    lots: dict[tuple[int, int], Decimal] = defaultdict(lambda: Decimal("0"))
    for instrument_id, lot_id, quantity, transaction_type in txs:
        key = (instrument_id, lot_id)
        if transaction_type == TransactionType.BUY:
            lots[key] += Decimal(str(quantity))
        else:
            lots[key] -= Decimal(str(quantity))
    return {key: qty for key, qty in lots.items() if qty > 0}


@api_router.get("/instruments/{instrument_id}/price-series")
def instrument_price_series(
    instrument_id: int,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    initial_investment: Decimal = Query(default=Decimal("1000000"), gt=0),
    db: Session = Depends(get_db),
) -> JsonDict:
    validate_date_range(start_date, end_date)
    instrument = db.get(Instrument, instrument_id)
    if instrument is None:
        raise HTTPException(status_code=404, detail="Instrument not found.")
    all_stmt = select(InstrumentPrice).where(InstrumentPrice.instrument_id == instrument_id).order_by(InstrumentPrice.asof_date)
    all_rows = db.scalars(all_stmt).all()
    available_start = all_rows[0].asof_date if all_rows else None
    available_end = all_rows[-1].asof_date if all_rows else None
    rows = [row for row in all_rows if (start_date is None or row.asof_date >= start_date) and (end_date is None or row.asof_date <= end_date)]
    if not rows:
        return {"instrument_id": instrument.id, "instrument_name": instrument.name, "series": [], "available_start_date": available_start, "available_end_date": available_end}
    base_price = Decimal(str(rows[0].price))
    if base_price <= 0:
        return {"instrument_id": instrument.id, "series": []}
    units = initial_investment / base_price
    series = []
    for row in rows:
        price = Decimal(str(row.price))
        value = units * price
        series.append(
            {
                "asof_date": row.asof_date,
                "price": str(price),
                "portfolio_value": str(value.quantize(Decimal("0.01"))),
                "cumulative_return": str((value / initial_investment) - Decimal("1")),
            }
        )
    return {
        "instrument_id": instrument.id,
        "instrument_name": instrument.name,
        "initial_investment": str(initial_investment),
        "base_date": rows[0].asof_date,
        "available_start_date": available_start,
        "available_end_date": available_end,
        "series": series,
    }


@api_router.post("/portfolios/{portfolio_id}/compute-analytics")
def compute_analytics(portfolio_id: int, payload: DateRangeRequest, db: Session = Depends(get_db)) -> JsonDict:
    validate_date_range(payload.start_date, payload.end_date)
    portfolio = db.get(Portfolio, portfolio_id)
    if portfolio is None:
        raise HTTPException(status_code=404, detail="Portfolio not found.")
    instrument_ids = db.scalars(
        select(Transaction.instrument_id).where(Transaction.portfolio_id == portfolio_id).distinct()
    ).all()
    if not instrument_ids:
        return {"instrument_returns_upserted": 0, "portfolio_nav_upserted": 0}
    returns_rows = 0
    for instrument_id in instrument_ids:
        prices = db.scalars(
            select(InstrumentPrice)
            .where(and_(InstrumentPrice.instrument_id == instrument_id, InstrumentPrice.asof_date <= payload.end_date))
            .order_by(InstrumentPrice.asof_date)
        ).all()
        prev_price: Decimal | None = None
        for row in prices:
            current_price = Decimal(str(row.price))
            if prev_price is None:
                prev_price = current_price
                continue
            if row.asof_date < payload.start_date or prev_price <= 0:
                prev_price = current_price
                continue
            daily_return = (current_price / prev_price) - Decimal("1")
            existing = db.scalar(
                select(InstrumentReturn).where(
                    and_(InstrumentReturn.instrument_id == instrument_id, InstrumentReturn.asof_date == row.asof_date)
                )
            )
            if existing:
                existing.daily_return = daily_return
            else:
                db.add(InstrumentReturn(instrument_id=instrument_id, asof_date=row.asof_date, daily_return=daily_return))
            returns_rows += 1
            prev_price = current_price
    nav_dates = db.scalars(
        select(InstrumentPrice.asof_date)
        .where(
            and_(
                InstrumentPrice.instrument_id.in_(instrument_ids),
                InstrumentPrice.asof_date >= payload.start_date,
                InstrumentPrice.asof_date <= payload.end_date,
            )
        )
        .distinct()
        .order_by(InstrumentPrice.asof_date)
    ).all()
    nav_rows = 0
    for asof in nav_dates:
        nav = Decimal("0")
        for (instrument_id, _lot_id), qty in positions_by_lot(db, portfolio_id, asof).items():
            px = db.scalar(
                select(InstrumentPrice)
                .where(and_(InstrumentPrice.instrument_id == instrument_id, InstrumentPrice.asof_date <= asof))
                .order_by(desc(InstrumentPrice.asof_date))
            )
            if px:
                nav += qty * Decimal(str(px.price))
        existing_nav = db.scalar(select(PortfolioNav).where(and_(PortfolioNav.portfolio_id == portfolio_id, PortfolioNav.asof_date == asof)))
        if existing_nav:
            existing_nav.nav = nav
        else:
            db.add(PortfolioNav(portfolio_id=portfolio_id, asof_date=asof, nav=nav))
        nav_rows += 1
    db.commit()
    return {"instrument_returns_upserted": returns_rows, "portfolio_nav_upserted": nav_rows}


@api_router.post("/portfolios/{portfolio_id}/return-snapshots/daily", response_model=list[PortfolioReturnSnapshotRead])
def compute_daily_return_snapshots(
    portfolio_id: int, payload: DateRangeRequest, db: Session = Depends(get_db)
) -> list[PortfolioReturnSnapshot]:
    validate_date_range(payload.start_date, payload.end_date)
    portfolio = db.get(Portfolio, portfolio_id)
    if portfolio is None:
        raise HTTPException(status_code=404, detail="Portfolio not found.")
    return materialize_daily_return_snapshots(
        db,
        portfolio_id=portfolio_id,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )


@api_router.get("/portfolios/{portfolio_id}/positions-asof")
def positions_asof(portfolio_id: int, asof_date: date = Query(), db: Session = Depends(get_db)) -> JsonDict:
    portfolio = db.get(Portfolio, portfolio_id)
    if portfolio is None:
        raise HTTPException(status_code=404, detail="Portfolio not found.")
    points = []
    total_pnl = Decimal("0")
    total_value = Decimal("0")
    for (instrument_id, lot_id), qty in sorted(positions_by_lot(db, portfolio_id, asof_date).items()):
        buy_txs = db.scalars(
            select(Transaction).where(
                and_(
                    Transaction.portfolio_id == portfolio_id,
                    Transaction.instrument_id == instrument_id,
                    Transaction.lot_id == lot_id,
                    Transaction.transaction_type == TransactionType.BUY,
                    Transaction.asof_date <= asof_date,
                )
            )
        ).all()
        cost_qty = sum((Decimal(str(tx.quantity)) for tx in buy_txs), Decimal("0"))
        cost_sum = sum((Decimal(str(tx.quantity)) * Decimal(str(tx.price)) for tx in buy_txs), Decimal("0"))
        avg_cost = cost_sum / cost_qty if cost_qty > 0 else Decimal("0")
        px = db.scalar(
            select(InstrumentPrice)
            .where(and_(InstrumentPrice.instrument_id == instrument_id, InstrumentPrice.asof_date <= asof_date))
            .order_by(desc(InstrumentPrice.asof_date))
        )
        market_price = Decimal(str(px.price)) if px else Decimal("0")
        market_value = market_price * qty
        pnl = (market_price - avg_cost) * qty
        total_value += market_value
        total_pnl += pnl
        instrument = db.get(Instrument, instrument_id)
        points.append(
            {
                "instrument_id": instrument_id,
                "instrument_name": instrument.name if instrument else "",
                "lot_id": lot_id,
                "quantity": str(qty),
                "avg_cost": str(avg_cost),
                "market_price": str(market_price),
                "market_value": str(market_value),
                "unrealized_pnl": str(pnl),
            }
        )
    return {
        "portfolio_id": portfolio_id,
        "asof_date": asof_date,
        "positions": points,
        "total_market_value": str(total_value),
        "total_unrealized_pnl": str(total_pnl),
    }


@api_router.get("/portfolios/{portfolio_id}/nav-series")
def nav_series(portfolio_id: int, start_date: date | None = Query(default=None), end_date: date | None = Query(default=None), db: Session = Depends(get_db)) -> JsonDict:
    validate_date_range(start_date, end_date)
    stmt = select(PortfolioNav).where(PortfolioNav.portfolio_id == portfolio_id).order_by(PortfolioNav.asof_date)
    if start_date:
        stmt = stmt.where(PortfolioNav.asof_date >= start_date)
    if end_date:
        stmt = stmt.where(PortfolioNav.asof_date <= end_date)
    series = []
    base_nav = None
    for row in db.scalars(stmt).all():
        nav = Decimal(str(row.nav))
        if base_nav is None:
            base_nav = nav
        ret = Decimal("0") if base_nav == Decimal("0") else (nav / base_nav) - Decimal("1")
        series.append({"asof_date": row.asof_date, "nav": str(nav), "portfolio_return": str(ret)})
    return {"portfolio_id": portfolio_id, "series": series}


@api_router.get("/portfolios/{portfolio_id}/transactions-by-instrument")
def transactions_by_instrument(portfolio_id: int, instrument_id: int = Query(), db: Session = Depends(get_db)) -> JsonDict:
    txs = db.scalars(
        select(Transaction)
        .where(and_(Transaction.portfolio_id == portfolio_id, Transaction.instrument_id == instrument_id))
        .order_by(Transaction.asof_date, Transaction.id)
    ).all()
    return {
        "portfolio_id": portfolio_id,
        "transactions": [
            {
                "id": tx.id,
                "asof_date": tx.asof_date,
                "instrument_id": tx.instrument_id,
                "lot_id": tx.lot_id,
                "quantity": tx.quantity,
                "price": tx.price,
                "transaction_type": tx.transaction_type,
            }
            for tx in txs
        ],
    }


api_router.include_router(create_crud_router(model=User, create_schema=UserCreate, update_schema=UserUpdate, read_schema=UserRead), prefix="/users", tags=["users"])
api_router.include_router(create_crud_router(model=Address, create_schema=AddressCreate, update_schema=AddressUpdate, read_schema=AddressRead), prefix="/addresses", tags=["addresses"])
api_router.include_router(create_crud_router(model=Role, create_schema=RoleCreate, update_schema=RoleUpdate, read_schema=RoleRead), prefix="/roles", tags=["roles"])
api_router.include_router(create_crud_router(model=Staff, create_schema=StaffCreate, update_schema=StaffUpdate, read_schema=StaffRead), prefix="/staff", tags=["staff"])
api_router.include_router(create_crud_router(model=UserAttribute, create_schema=UserAttributeCreate, update_schema=UserAttributeUpdate, read_schema=UserAttributeRead), prefix="/user-attributes", tags=["user-attributes"])
api_router.include_router(create_crud_router(model=Instrument, create_schema=InstrumentCreate, update_schema=InstrumentUpdate, read_schema=InstrumentRead), prefix="/instruments", tags=["instruments"])
api_router.include_router(create_crud_router(model=InstrumentId, create_schema=InstrumentIdCreate, update_schema=InstrumentIdUpdate, read_schema=InstrumentIdRead), prefix="/instrument-ids", tags=["instrument-ids"])
api_router.include_router(create_crud_router(model=Portfolio, create_schema=PortfolioCreate, update_schema=PortfolioUpdate, read_schema=PortfolioRead), prefix="/portfolios", tags=["portfolios"])
api_router.include_router(create_crud_router(model=PortfolioAccess, create_schema=PortfolioAccessCreate, update_schema=PortfolioAccessUpdate, read_schema=PortfolioAccessRead), prefix="/portfolio-access", tags=["portfolio-access"])
api_router.include_router(create_crud_router(model=PortfolioAttribute, create_schema=PortfolioAttributeCreate, update_schema=PortfolioAttributeUpdate, read_schema=PortfolioAttributeRead), prefix="/portfolio-attributes", tags=["portfolio-attributes"])
api_router.include_router(create_crud_router(model=Transaction, create_schema=TransactionCreate, update_schema=TransactionUpdate, read_schema=TransactionRead, query_hook=date_range_hook("asof_date")), prefix="/transactions", tags=["transactions"])
api_router.include_router(create_crud_router(model=TransactionAttribute, create_schema=TransactionAttributeCreate, update_schema=TransactionAttributeUpdate, read_schema=TransactionAttributeRead), prefix="/transaction-attributes", tags=["transaction-attributes"])
api_router.include_router(create_crud_router(model=Position, create_schema=PositionCreate, update_schema=PositionUpdate, read_schema=PositionRead, query_hook=position_date_range_hook), prefix="/positions", tags=["positions"])
api_router.include_router(create_crud_router(model=InstrumentPrice, create_schema=InstrumentPriceCreate, update_schema=InstrumentPriceUpdate, read_schema=InstrumentPriceRead, query_hook=instrument_price_hook), prefix="/instrument-prices", tags=["instrument-prices"])
api_router.include_router(create_crud_router(model=InstrumentReturn, create_schema=InstrumentReturnCreate, update_schema=InstrumentReturnUpdate, read_schema=InstrumentReturnRead, query_hook=date_range_hook("asof_date")), prefix="/instrument-returns", tags=["instrument-returns"])
api_router.include_router(create_crud_router(model=PortfolioNav, create_schema=PortfolioNavCreate, update_schema=PortfolioNavUpdate, read_schema=PortfolioNavRead, query_hook=date_range_hook("asof_date")), prefix="/portfolio-nav", tags=["portfolio-nav"])
api_router.include_router(create_crud_router(model=PortfolioReturnSnapshot, create_schema=PortfolioReturnSnapshotCreate, update_schema=PortfolioReturnSnapshotUpdate, read_schema=PortfolioReturnSnapshotRead, query_hook=date_range_hook("asof_date")), prefix="/portfolio-return-snapshots", tags=["portfolio-return-snapshots"])
