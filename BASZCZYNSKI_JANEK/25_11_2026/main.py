import os
from pathlib import Path
import sqlite3
from fastapi import Depends, FastAPI, HTTPException, Path as FastApiPath, status

from models import (
    AddServiceRequest,
    OrderCreateRequest,
    OrderDetailsResponse,
)
from service import (
    addServiceToOrder,
    completeOrder,
    createOrder,
    getConnection,
    getOrder,
)

app = FastAPI(title="Automotive Service Management API")

defaultDbPath = Path(__file__).resolve().parent / "service.db"
dbPath = Path(os.getenv("DATABASE_PATH", str(defaultDbPath)))


def getDb():
    """Provide a SQLite connection per request with foreign keys enabled."""
    conn = getConnection(dbPath)
    try:
        yield conn
    finally:
        conn.close()


@app.post(
    "/orders",
    response_model=OrderDetailsResponse,
    status_code=status.HTTP_201_CREATED,
)
def createOrderEndpoint(
    payload: OrderCreateRequest,
    conn: sqlite3.Connection = Depends(getDb),
) -> OrderDetailsResponse:
    """Create a new service order."""
    try:
        orderId = createOrder(
            conn=conn,
            vehicleId=payload.vehicleId,
            mechanicId=payload.mechanicId,
            description=payload.description,
        )
        orderData = getOrder(conn=conn, orderId=orderId)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return OrderDetailsResponse(**orderData)


@app.post(
    "/orders/{order_id}/services",
    response_model=OrderDetailsResponse,
    status_code=status.HTTP_201_CREATED,
)
def addServiceEndpoint(
    payload: AddServiceRequest,
    orderId: int = FastApiPath(..., alias="order_id", gt=0),
    conn: sqlite3.Connection = Depends(getDb),
) -> OrderDetailsResponse:
    """Add a service line to an existing service order."""
    try:
        addServiceToOrder(
            conn=conn,
            orderId=orderId,
            serviceId=payload.serviceId,
            hoursWorked=payload.hoursWorked,
            finalPrice=payload.finalPrice,
        )
        orderData = getOrder(conn=conn, orderId=orderId)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return OrderDetailsResponse(**orderData)


@app.post(
    "/orders/{order_id}/complete",
    response_model=OrderDetailsResponse,
    status_code=status.HTTP_200_OK,
)
def completeOrderEndpoint(
    orderId: int = FastApiPath(..., alias="order_id", gt=0),
    conn: sqlite3.Connection = Depends(getDb),
) -> OrderDetailsResponse:
    """Complete a service order."""
    try:
        completeOrder(conn=conn, orderId=orderId)
        orderData = getOrder(conn=conn, orderId=orderId)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return OrderDetailsResponse(**orderData)


@app.get(
    "/orders/{order_id}",
    response_model=OrderDetailsResponse,
    status_code=status.HTTP_200_OK,
)
def getOrderEndpoint(
    orderId: int = FastApiPath(..., alias="order_id", gt=0),
    conn: sqlite3.Connection = Depends(getDb),
) -> OrderDetailsResponse:
    """Return details of one service order and its service lines."""
    try:
        orderData = getOrder(conn=conn, orderId=orderId)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return OrderDetailsResponse(**orderData)