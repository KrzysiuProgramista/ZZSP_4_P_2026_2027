from __future__ import annotations

import os
from pathlib import Path
import sqlite3
from typing import Generator

from fastapi import Depends, FastAPI, HTTPException, Path as FastAPIPath, status

from models import (
    AddServiceRequest,
    MessageResponse,
    OrderCreateRequest,
    OrderCreateResponse,
    OrderDetailResponse,
)
from service import (
    ConflictError,
    NotFoundError,
    add_service_to_order,
    complete_order,
    configure_connection,
    create_order,
    get_order_details,
)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "database" / "workshop.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"


def init_database(db_path: Path = DEFAULT_DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        configure_connection(conn)
        if SCHEMA_PATH.exists():
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


def get_db() -> Generator[sqlite3.Connection, None, None]:
    db_file = os.environ.get("WORKSHOP_DB_PATH")
    target = Path(db_file) if db_file else DEFAULT_DB_PATH
    if target != Path(":memory:") and not target.exists() and SCHEMA_PATH.exists():
        init_database(target)

    conn = sqlite3.connect(str(target))
    try:
        configure_connection(conn)
        yield conn
    finally:
        conn.close()


app = FastAPI(
    title="Automotive Service Management System",
    version="1.0.0",
    description="REST API for managing car workshop repair orders and performed services.",
)


@app.on_event("startup")
def on_startup() -> None:
    db_file = os.environ.get("WORKSHOP_DB_PATH")
    target = Path(db_file) if db_file else DEFAULT_DB_PATH
    if target != Path(":memory:"):
        init_database(target)


@app.post(
    "/orders",
    response_model=OrderCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def api_create_order(
    payload: OrderCreateRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> OrderCreateResponse:
    try:
        order_id = create_order(
            conn=conn,
            vehicle_id=payload.vehicle_id,
            mechanic_id=payload.mechanic_id,
            description=payload.description,
        )
        return OrderCreateResponse(id=order_id, status="received")
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@app.post(
    "/orders/{order_id}/services",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def api_add_service_to_order(
    payload: AddServiceRequest,
    order_id: int = FastAPIPath(..., gt=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> MessageResponse:
    try:
        add_service_to_order(
            conn=conn,
            order_id=order_id,
            service_id=payload.service_id,
            hours_worked=payload.hours_worked,
            final_price=payload.final_price,
        )
        return MessageResponse(
            message="Service added to order.",
            order_id=order_id,
            status="in_progress",
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@app.post(
    "/orders/{order_id}/complete",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def api_complete_order(
    order_id: int = FastAPIPath(..., gt=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> MessageResponse:
    try:
        complete_order(conn=conn, order_id=order_id)
        return MessageResponse(
            message="Service order completed.",
            order_id=order_id,
            status="completed",
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@app.get(
    "/orders/{order_id}",
    response_model=OrderDetailResponse,
    status_code=status.HTTP_200_OK,
)
def api_get_order(
    order_id: int = FastAPIPath(..., gt=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> OrderDetailResponse:
    try:
        details = get_order_details(conn=conn, order_id=order_id)
        return OrderDetailResponse(**details)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
