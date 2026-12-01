from fastapi import FastAPI, HTTPException, Path

from models import (
    MessageResponse,
    OrderCreate,
    OrderCreatedResponse,
    OrderDetailResponse,
    OrderServiceCreate,
)
import service

app = FastAPI(title="Automotive Service Management System")


@app.post("/orders", response_model=OrderCreatedResponse, status_code=201)
def create_order_endpoint(payload: OrderCreate):
    conn = service.get_connection()
    try:
        order_id = service.create_order(
            conn,
            payload.vehicle_id,
            payload.mechanic_id,
            payload.description,
        )
        return OrderCreatedResponse(id=order_id, message="Service order created.")
    except LookupError as err:
        raise HTTPException(status_code=404, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=409, detail=str(err))
    finally:
        conn.close()


@app.post("/orders/{order_id}/services", response_model=MessageResponse, status_code=201)
def add_service_endpoint(
    payload: OrderServiceCreate,
    order_id: int = Path(..., gt=0),
):
    conn = service.get_connection()
    try:
        service.add_service_to_order(
            conn,
            order_id,
            payload.service_id,
            payload.hours_worked,
            payload.final_price,
        )
        return MessageResponse(message="Service added to order.")
    except LookupError as err:
        raise HTTPException(status_code=404, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=409, detail=str(err))
    finally:
        conn.close()


@app.post("/orders/{order_id}/complete", response_model=MessageResponse, status_code=200)
def complete_order_endpoint(order_id: int = Path(..., gt=0)):
    conn = service.get_connection()
    try:
        service.complete_order(conn, order_id)
        return MessageResponse(message="Service order completed.")
    except LookupError as err:
        raise HTTPException(status_code=404, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=409, detail=str(err))
    finally:
        conn.close()


@app.get("/orders/{order_id}", response_model=OrderDetailResponse, status_code=200)
def get_order_endpoint(order_id: int = Path(..., gt=0)):
    conn = service.get_connection()
    try:
        order = service.get_order(conn, order_id)
        return order
    except LookupError as err:
        raise HTTPException(status_code=404, detail=str(err))
    finally:
        conn.close()