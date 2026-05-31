## Wealth Manager Backend

FastAPI implementation of the investment management API modeled after
`investment_management_djrest`.

### Run

```bash
uv sync
uv run wealth-manager-backend
```

The API starts on `http://127.0.0.1:8000`.

### Configuration

Settings use environment variables with the `WEALTH_MANAGER_` prefix.

```bash
WEALTH_MANAGER_DATABASE_URL=sqlite:///./wealth_manager.db
WEALTH_MANAGER_JWT_SECRET_KEY=change-me
```

OpenAPI docs are available at `/docs` when the server is running.

### Migrate Django SQLite Data

```bash
uv run migrate-django-sqlite
```

The default source is:

```text
/Users/samrullo/programming/pyprojects/web_app_projects/investment_management_djrest/db.sqlite3
```

Use `--replace` if the target database already has copied data.
