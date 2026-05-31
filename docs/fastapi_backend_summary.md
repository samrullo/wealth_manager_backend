# FastAPI Backend Summary

This project recreates the data model and API surface from
`/Users/samrullo/programming/pyprojects/web_app_projects/investment_management_djrest`
as a FastAPI application.

## Project Setup

- Created a `uv` Python package with `pyproject.toml`, `uv.lock`, and `.venv`.
- Added runtime dependencies for FastAPI, Uvicorn, SQLAlchemy, Pydantic settings, JWT handling, password hashing, multipart parsing, and email validation.
- Added dev dependencies for `pytest` and `httpx`.
- The app entry point is `wealth_manager_backend.main:app`; the console script is `wealth-manager-backend`.

## Implemented Models

The SQLAlchemy models mirror the Django models and constraints:

- User domain: `AuthUser`, `User`, `Address`, `Role`, `Staff`, `UserAttribute`
- Investment domain: `Instrument`, `InstrumentId`, `InstrumentPrice`, `InstrumentReturn`
- Portfolio domain: `Portfolio`, `PortfolioAccess`, `PortfolioAttribute`, `PortfolioNav`
- Trading/holding domain: `Transaction`, `TransactionAttribute`, `Position`

Unique constraints from Django are preserved for instrument identifiers, shared portfolio access, position lot starts, instrument prices/returns, and portfolio NAV rows.

## API Coverage

The API is mounted under `/api` and includes CRUD routes matching the Django REST router prefixes:

- `/api/users`
- `/api/addresses`
- `/api/roles`
- `/api/staff`
- `/api/user-attributes`
- `/api/instruments`
- `/api/instrument-ids`
- `/api/portfolios`
- `/api/portfolio-access`
- `/api/portfolio-attributes`
- `/api/transactions`
- `/api/transaction-attributes`
- `/api/positions`
- `/api/instrument-prices`
- `/api/instrument-returns`
- `/api/portfolio-nav`

Auth-compatible routes were also added:

- `/api/token`
- `/api/token/refresh`
- `/api/auth/login`
- `/api/auth/logout`
- `/api/auth/me`
- `/api/auth/register`
- `/api/auth/forgot-password`
- `/api/auth/reset-password`

## Analytics Endpoints

The Django custom actions were recreated:

- `GET /api/instruments/{instrument_id}/price-series`
- `POST /api/portfolios/{portfolio_id}/compute-analytics`
- `GET /api/portfolios/{portfolio_id}/positions-asof`
- `GET /api/portfolios/{portfolio_id}/nav-series`
- `GET /api/portfolios/{portfolio_id}/transactions-by-instrument`

Date range filters were added for transactions, instrument prices, instrument returns, portfolio NAV, and overlapping position ranges.

## Notes

- SQLite is the default database via `WEALTH_MANAGER_DATABASE_URL=sqlite:///./wealth_manager.db`.
- Tables are created on application startup for this first implementation.
- Django SQLite data can be migrated with `uv run migrate-django-sqlite`.
- The Django app has request-user portfolio permission logic. This FastAPI version includes the data model and auth primitives, but full per-request portfolio authorization policy can be tightened in a later task.

## Migrated Data

The Django SQLite database was migrated from:

`/Users/samrullo/programming/pyprojects/web_app_projects/investment_management_djrest/db.sqlite3`

Migrated row counts:

- `auth_users`: 8
- `investment_user`: 6
- `instruments`: 2,284
- `instrument_ids`: 2,284
- `instrument_prices`: 2,806,013
- `instrument_returns`: 120
- `portfolios`: 4
- `portfolio_access`: 1
- `transactions`: 19
- `portfolio_nav`: 120

Empty source tables were also migrated as empty target tables: addresses, roles, staff, user attributes, portfolio attributes, transaction attributes, and positions.
