from datetime import date
from decimal import Decimal

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from wealth_manager_backend.models import PortfolioNav, PortfolioReturnSnapshot, ReturnPeriod


def materialize_daily_return_snapshots(
    db: Session,
    *,
    portfolio_id: int,
    start_date: date,
    end_date: date,
) -> list[PortfolioReturnSnapshot]:
    nav_rows = db.scalars(
        select(PortfolioNav)
        .where(and_(PortfolioNav.portfolio_id == portfolio_id, PortfolioNav.asof_date <= end_date))
        .order_by(PortfolioNav.asof_date, PortfolioNav.id)
    ).all()

    snapshots: list[PortfolioReturnSnapshot] = []
    previous_nav: PortfolioNav | None = None
    for current_nav in nav_rows:
        if previous_nav is None:
            previous_nav = current_nav
            continue

        if current_nav.asof_date < start_date:
            previous_nav = current_nav
            continue

        start_value = Decimal(str(previous_nav.nav))
        end_value = Decimal(str(current_nav.nav))
        simple_return = None if start_value == Decimal("0") else (end_value / start_value) - Decimal("1")
        snapshot = db.scalar(
            select(PortfolioReturnSnapshot).where(
                and_(
                    PortfolioReturnSnapshot.portfolio_id == portfolio_id,
                    PortfolioReturnSnapshot.asof_date == current_nav.asof_date,
                    PortfolioReturnSnapshot.period == ReturnPeriod.DAILY,
                )
            )
        )
        if snapshot is None:
            snapshot = PortfolioReturnSnapshot(
                portfolio_id=portfolio_id,
                asof_date=current_nav.asof_date,
                period=ReturnPeriod.DAILY,
                start_value=start_value,
                end_value=end_value,
                net_cash_flow=Decimal("0"),
                simple_return=simple_return,
            )
            db.add(snapshot)
        else:
            snapshot.start_value = start_value
            snapshot.end_value = end_value
            snapshot.net_cash_flow = Decimal("0")
            snapshot.simple_return = simple_return
        snapshots.append(snapshot)
        previous_nav = current_nav

    db.commit()
    for snapshot in snapshots:
        db.refresh(snapshot)
    return snapshots
