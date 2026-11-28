
import os
import sqlite3
from typing import Generator

from fastapi import Depends, FastAPI, HTTPException, Path, status

from models import (
    AddServiceRequest,
    MessageResponse,
    OrderCreateRequest,
    OrderCreateResponse,
    OrderDetailsResponse,
)
import service

DATABASE_PATH = os.getenv("DATABASE_PATH", "workshop.db")

app = FastAPI(
    title="Automotive Service Management System",
    version="1.0.0",
)


def get_db() -> Generator[sqlite3.Connection, None, None]:
    conn = service.get_connection(DATABASE_PATH)
    try:
        yield conn
    finally:
        conn.close()


@app.post(
    "/orders",
    response_model=OrderCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order_endpoint(
    payload: OrderCreateRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> OrderCreateResponse:
    try:
        order_id = service.create_order(
            conn=conn,
            vehicle_id=payload.vehicle_id,
            mechanic_id=payload.mechanic_id,
            description=payload.description,
        )
        return OrderCreateResponse(id=order_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@app.post(
    "/orders/{order_id}/services",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_service_to_order_endpoint(
    payload: AddServiceRequest,
    order_id: int = Path(..., gt=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> MessageResponse:
    try:
        service.add_service_to_order(
            conn=conn,
            order_id=order_id,
            service_id=payload.service_id,
            hours_worked=payload.hours_worked,
            final_price=payload.final_price,
        )
        return MessageResponse(message="Service added to order successfully")
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@app.post(
    "/orders/{order_id}/complete",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def complete_order_endpoint(
    order_id: int = Path(..., gt=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> MessageResponse:
    try:
        service.complete_order(conn=conn, order_id=order_id)
        return MessageResponse(message="Service order completed successfully")
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@app.get(
    "/orders/{order_id}",
    response_model=OrderDetailsResponse,
    status_code=status.HTTP_200_OK,
)
def get_order_endpoint(
    order_id: int = Path(..., gt=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> OrderDetailsResponse:
    try:
        details = service.get_order_details(conn=conn, order_id=order_id)
        return OrderDetailsResponse(**details)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
