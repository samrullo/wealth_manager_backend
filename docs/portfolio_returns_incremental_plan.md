# Portfolio Returns Architecture Plan

This backend should evolve toward an event-driven portfolio ledger with derived valuation and performance snapshots. The durable source of truth is transaction and price data; dashboard and monitoring endpoints should read precomputed snapshots wherever possible.

## Target Architecture

- API layer: FastAPI routes expose portfolio, transaction, valuation, performance, benchmark, and alert workflows.
- Service layer: return calculation and monitoring logic lives outside routers.
- Persistence layer: SQLAlchemy models represent raw facts and derived snapshots.
- Job layer: scheduled/background processes refresh valuations, returns, benchmarks, and alerts.
- Analytics layer: expensive metrics are materialized into snapshot tables for fast reads.

The high-level data flow is:

```text
Transactions + Market Prices
        -> Portfolio Valuations
        -> Portfolio Return Snapshots
        -> Performance APIs / Alerts / Reports
```

## Incremental Implementation Roadmap

1. Add portfolio return snapshot storage and a simple daily return materialization endpoint from existing `PortfolioNav` rows.
2. Move existing NAV and position analytics out of routers into dedicated services.
3. Expand transaction types to model cash flows, income, fees, taxes, transfers, and corporate actions.
4. Add cash-flow aware daily return calculations, starting with simple time-weighted daily returns.
5. Add period snapshots for MTD, QTD, YTD, 1Y, 3Y, and since-inception returns.
6. Add benchmark models and benchmark comparison snapshots.
7. Add monitoring rule and alert event models for return, drawdown, concentration, stale price, and missing price checks.
8. Add job entry points for price import, valuation refresh, return snapshot refresh, and alert checks.
9. Add repository modules and tighten API/service boundaries once the behavior is stable.
10. Add Alembic migrations, broader tests, and production observability hooks.

## Iteration 1 Scope

Goal: create the first derived performance snapshot path without changing the existing transaction or NAV behavior.

Deliverables:

- `PortfolioReturnSnapshot` SQLAlchemy model.
- Pydantic create/update/read schemas.
- CRUD endpoints under `/api/portfolio-return-snapshots`.
- Service function to compute daily simple returns from existing `PortfolioNav` rows.
- Endpoint: `POST /api/portfolios/{portfolio_id}/return-snapshots/daily`.

Non-goals for iteration 1:

- Cash-flow adjusted returns.
- Background workers.
- Benchmark comparisons.
- Alert rules.
- Alembic migrations.
