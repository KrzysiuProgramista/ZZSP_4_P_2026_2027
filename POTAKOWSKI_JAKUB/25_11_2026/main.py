"""HTTP adapter; database queries belong to the service module."""
import os
import sqlite3
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Path as PathParameter

import service
from models import NewOrder, NewLine, OrderView, LineReceipt, CompletionReceipt

app = FastAPI(title='Workshop API (savepoint edition)')
router = APIRouter(prefix='/orders', tags=['orders'])
DATABASE = Path(__file__).resolve().parent / 'database' / 'workshop.db'


def connection():
    database = sqlite3.connect(os.getenv('WORKSHOP_DB', str(DATABASE)))
    database.execute('PRAGMA foreign_keys=ON')
    try:
        yield database
    finally:
        database.close()


def perform(action, *args):
    try:
        return action(*args)
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


Db = Annotated[sqlite3.Connection, Depends(connection)]
Id = Annotated[int, PathParameter(gt=0)]


@router.post('', status_code=201, response_model=OrderView)
def make_order(payload: NewOrder, db: Db):
    number = perform(service.create_order, db, payload.vehicle_id, payload.mechanic_id, payload.description)
    return perform(service.get_order, db, number)


@router.post('/{order_id}/services', status_code=201, response_model=LineReceipt)
def add_line(order_id: Id, payload: NewLine, db: Db):
    perform(service.add_service_to_order, db, order_id, payload.service_id,
            payload.hours_worked, payload.final_price)
    return LineReceipt(order_id=order_id, service_id=payload.service_id, status='in_progress')


@router.post('/{order_id}/complete', status_code=200, response_model=CompletionReceipt)
def close_order(order_id: Id, db: Db):
    perform(service.complete_order, db, order_id)
    record = perform(service.get_order, db, order_id)
    return CompletionReceipt(order_id=order_id, status=record['status'], completed_at=record['completed_at'])


@router.get('/{order_id}', response_model=OrderView)
def show_order(order_id: Id, db: Db):
    return perform(service.get_order, db, order_id)


app.include_router(router)
