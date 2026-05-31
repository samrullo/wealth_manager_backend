import argparse
import sqlite3
from pathlib import Path

from sqlalchemy.engine import make_url

from wealth_manager_backend.config import get_settings
from wealth_manager_backend.database import create_db_and_tables


SOURCE_DEFAULT = Path(
    "/Users/samrullo/programming/pyprojects/web_app_projects/investment_management_djrest/db.sqlite3"
)


COPY_SPECS = [
    (
        "auth_users",
        ["id", "username", "email", "first_name", "last_name", "hashed_password", "is_superuser", "created_at", "updated_at"],
        'select id, username, email, first_name, last_name, password, is_superuser, date_joined, date_joined from src.auth_user',
    ),
    (
        "investment_user",
        ["id", "user_id", "phone", "created_at", "updated_at"],
        "select id, user_id, phone, created_at, updated_at from src.investment_user",
    ),
    (
        "investment_address",
        ["id", "user_id", "street", "city", "state", "zip_code", "country", "is_default", "created_at", "updated_at"],
        "select id, user_id, street, city, state, zip_code, country, is_default, created_at, updated_at from src.investment_address",
    ),
    (
        "investment_role",
        ["id", "name", "description", "created_at", "updated_at"],
        "select id, name, description, created_at, updated_at from src.investment_role",
    ),
    (
        "investment_staff",
        ["id", "user_id", "role_id", "created_at", "updated_at"],
        "select id, user_id, role_id, created_at, updated_at from src.investment_staff",
    ),
    (
        "investment_userattribute",
        ["id", "user_id", "attribute_name", "attribute_value", "created_at", "updated_at"],
        "select id, user_id, attribute_name, attribute_value, created_at, updated_at from src.investment_userattribute",
    ),
    (
        "instruments",
        ["id", "name", "asset_class", "created_at", "updated_at"],
        "select id, name, asset_class, created_at, updated_at from src.investment_instrument",
    ),
    (
        "instrument_ids",
        ["id", "instrument_id", "IDType", "IDValue", "created_at", "updated_at"],
        'select id, instrument_id, "IDType", "IDValue", created_at, updated_at from src.investment_instrumentid',
    ),
    (
        "portfolios",
        ["id", "user_id", "portfolio_name", "creation_date", "created_at", "updated_at"],
        "select id, user_id, portfolio_name, creation_date, created_at, updated_at from src.investment_portfolio",
    ),
    (
        "portfolio_access",
        ["id", "portfolio_id", "user_id", "access_level", "created_at", "updated_at"],
        "select id, portfolio_id, user_id, access_level, created_at, updated_at from src.investment_portfolioaccess",
    ),
    (
        "portfolio_attributes",
        ["id", "portfolio_id", "attribute_name", "attribute_value", "created_at", "updated_at"],
        "select id, portfolio_id, attribute_name, attribute_value, created_at, updated_at from src.investment_portfolioattribute",
    ),
    (
        "transactions",
        [
            "id",
            "asof_date",
            "portfolio_id",
            "instrument_id",
            "lot_id",
            "quantity",
            "price",
            "transaction_type",
            "created_at",
            "updated_at",
        ],
        "select id, asof_date, portfolio_id, instrument_id, lot_id, quantity, price, transaction_type, created_at, updated_at from src.investment_transaction",
    ),
    (
        "transaction_attributes",
        ["id", "transaction_id", "attribute_name", "attribute_value", "created_at", "updated_at"],
        "select id, transaction_id, attribute_name, attribute_value, created_at, updated_at from src.investment_transactionattribute",
    ),
    (
        "positions",
        [
            "id",
            "portfolio_id",
            "instrument_id",
            "lot_id",
            "start_date",
            "end_date",
            "quantity",
            "created_at",
            "updated_at",
        ],
        "select id, portfolio_id, instrument_id, lot_id, start_date, end_date, quantity, created_at, updated_at from src.investment_position",
    ),
    (
        "instrument_prices",
        ["id", "asof_date", "instrument_id", "price", "created_at"],
        "select id, asof_date, instrument_id, price, created_at from src.investment_instrumentprice",
    ),
    (
        "instrument_returns",
        ["id", "asof_date", "instrument_id", "daily_return", "created_at"],
        "select id, asof_date, instrument_id, daily_return, created_at from src.investment_instrumentreturn",
    ),
    (
        "portfolio_nav",
        ["id", "asof_date", "portfolio_id", "nav", "created_at"],
        "select id, asof_date, portfolio_id, nav, created_at from src.investment_portfolionav",
    ),
]


def sqlite_path_from_url(database_url: str) -> Path:
    url = make_url(database_url)
    if url.drivername != "sqlite":
        raise ValueError("This migration script only supports SQLite targets.")
    if database_url == "sqlite:///:memory:":
        raise ValueError("Cannot migrate into an in-memory SQLite database.")
    database = url.database
    if not database:
        raise ValueError("SQLite database URL does not include a database path.")
    return Path(database).resolve()


def quote_ident(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def table_count(conn: sqlite3.Connection, table_name: str) -> int:
    return int(conn.execute(f"select count(*) from {quote_ident(table_name)}").fetchone()[0])


def has_existing_data(conn: sqlite3.Connection) -> bool:
    for table_name, _columns, _select_sql in COPY_SPECS:
        if table_count(conn, table_name) > 0:
            return True
    return False


def reset_target(conn: sqlite3.Connection) -> None:
    for table_name, _columns, _select_sql in reversed(COPY_SPECS):
        conn.execute(f"delete from {quote_ident(table_name)}")


def migrate(source_db: Path, target_db: Path, replace: bool) -> dict[str, int]:
    if not source_db.exists():
        raise FileNotFoundError(f"Source SQLite database not found: {source_db}")

    create_db_and_tables()
    target_db.parent.mkdir(parents=True, exist_ok=True)

    counts: dict[str, int] = {}
    with sqlite3.connect(target_db) as conn:
        conn.execute("pragma foreign_keys = off")
        if has_existing_data(conn):
            if not replace:
                raise RuntimeError("Target database already has data. Re-run with --replace to overwrite copied tables.")
            reset_target(conn)

        conn.execute("attach database ? as src", (str(source_db),))
        for table_name, columns, select_sql in COPY_SPECS:
            quoted_columns = ", ".join(quote_ident(column) for column in columns)
            conn.execute(f"insert into {quote_ident(table_name)} ({quoted_columns}) {select_sql}")
            counts[table_name] = table_count(conn, table_name)
        conn.commit()
        conn.execute("detach database src")
        conn.execute("pragma foreign_keys = on")
        conn.commit()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate data from the Django REST SQLite database.")
    parser.add_argument("--source-db", type=Path, default=SOURCE_DEFAULT)
    parser.add_argument("--target-db", type=Path, default=None)
    parser.add_argument("--replace", action="store_true", help="Delete existing target rows before copying.")
    args = parser.parse_args()

    target_db = args.target_db or sqlite_path_from_url(get_settings().database_url)
    counts = migrate(args.source_db.resolve(), target_db.resolve(), args.replace)
    for table_name, count in counts.items():
        print(f"{table_name}: {count}")


if __name__ == "__main__":
    main()
