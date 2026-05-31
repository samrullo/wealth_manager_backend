from collections.abc import Callable
from datetime import date
from typing import Any, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import Select, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from wealth_manager_backend.database import get_db

ModelT = TypeVar("ModelT")


def apply_updates(instance: Any, payload: BaseModel) -> Any:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(instance, field, value)
    return instance


def commit_or_409(db: Session, instance: Any) -> Any:
    try:
        db.add(instance)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Database constraint violation.") from exc
    db.refresh(instance)
    return instance


def create_crud_router(
    *,
    model: type[ModelT],
    create_schema: type[BaseModel],
    update_schema: type[BaseModel],
    read_schema: type[BaseModel],
    query_hook: Callable[[Select[tuple[ModelT]], Session, dict[str, Any]], Select[tuple[ModelT]]] | None = None,
) -> APIRouter:
    router = APIRouter()

    @router.get("/", response_model=list[read_schema])  # type: ignore[valid-type]
    def list_items(
        db: Session = Depends(get_db),
        start_date: date | None = Query(default=None),
        end_date: date | None = Query(default=None),
        instrument_identifier_id: str | None = Query(default=None),
        instrument_id_type: str | None = Query(default=None),
        instrument_id_value: str | None = Query(default=None),
    ):
        stmt = select(model).order_by(model.id)  # type: ignore[attr-defined]
        if query_hook:
            stmt = query_hook(
                stmt,
                db,
                {
                    "start_date": start_date,
                    "end_date": end_date,
                    "instrument_identifier_id": instrument_identifier_id,
                    "instrument_id_type": instrument_id_type,
                    "instrument_id_value": instrument_id_value,
                },
            )
        return db.scalars(stmt).all()

    @router.post("/", response_model=read_schema, status_code=status.HTTP_201_CREATED)  # type: ignore[valid-type]
    def create_item(payload: create_schema, db: Session = Depends(get_db)):  # type: ignore[valid-type]
        return commit_or_409(db, model(**payload.model_dump()))

    @router.get("/{item_id}", response_model=read_schema)  # type: ignore[valid-type]
    def get_item(item_id: int, db: Session = Depends(get_db)):
        item = db.get(model, item_id)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found.")
        return item

    @router.patch("/{item_id}", response_model=read_schema)  # type: ignore[valid-type]
    def update_item(item_id: int, payload: update_schema, db: Session = Depends(get_db)):  # type: ignore[valid-type]
        item = db.get(model, item_id)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found.")
        apply_updates(item, payload)
        return commit_or_409(db, item)

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_item(item_id: int, db: Session = Depends(get_db)):
        item = db.get(model, item_id)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found.")
        db.delete(item)
        db.commit()
        return None

    return router
