from fastapi import FastAPI

from wealth_manager_backend.database import create_db_and_tables
from wealth_manager_backend.routers import api_router


def create_app() -> FastAPI:
    app = FastAPI(title="Wealth Manager Backend")

    @app.on_event("startup")
    def on_startup() -> None:
        create_db_and_tables()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(api_router)
    return app


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run("wealth_manager_backend.main:app", host="127.0.0.1", port=8000, reload=True)

