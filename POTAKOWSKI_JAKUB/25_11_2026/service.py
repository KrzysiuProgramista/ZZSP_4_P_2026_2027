"""Functional service layer with per-operation SQLite savepoints."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from math import isfinite


@contextmanager
def atomic(conn):
    # A SAVEPOINT also works when the caller already has an open transaction.
    conn.execute('SAVEPOINT operation')
    try:
        yield
    except BaseException:
        conn.execute('ROLLBACK TO operation')
        conn.execute('RELEASE operation')
        raise
    else:
        conn.execute('RELEASE operation')


def require_id(value, label):
    if type(value) is not int or value < 1:
        raise ValueError(f'{label} must be a positive integer')


def timestamp():
    return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')


def require_row(conn, query, params, label):
    record = conn.execute(query, params).fetchone()
    if record is None:
        raise LookupError(f'{label} does not exist')
    return record


def create_order(conn: sqlite3.Connection, vehicle_id: int, mechanic_id: int, description: str) -> int:
    require_id(vehicle_id, 'vehicle')
    require_id(mechanic_id, 'mechanic')
    if not isinstance(description, str) or not description.strip():
        raise ValueError('description is required')
    with atomic(conn):
        require_row(conn, 'SELECT id FROM vehicles WHERE id=?', (vehicle_id,), 'vehicle')
        active, = require_row(conn, 'SELECT active FROM mechanics WHERE id=?', (mechanic_id,), 'mechanic')
        if not active:
            raise ValueError('mechanic is inactive')
        result = conn.execute('INSERT INTO service_orders (vehicle_id,mechanic_id,received_at,completed_at,status,description) '
                              'VALUES (?,?,?,NULL,?,?)',
                              (vehicle_id, mechanic_id, timestamp(), 'received', description.strip()))
        return result.lastrowid


def add_service_to_order(conn: sqlite3.Connection, order_id: int, service_id: int,
                         hours_worked: float, final_price: float) -> None:
    require_id(order_id, 'order')
    require_id(service_id, 'service')
    if type(hours_worked) not in (float, int) or not isfinite(hours_worked) or hours_worked <= 0:
        raise ValueError('hours_worked must be positive and finite')
    if type(final_price) not in (float, int) or not isfinite(final_price) or final_price < 0:
        raise ValueError('final_price cannot be negative or infinite')
    with atomic(conn):
        status, = require_row(conn, 'SELECT status FROM service_orders WHERE id=?', (order_id,), 'order')
        require_row(conn, 'SELECT id FROM services WHERE id=?', (service_id,), 'service')
        if status not in ('received', 'in_progress'):
            raise ValueError('cannot add services to a closed order')
        duplicate = conn.execute('SELECT 1 FROM order_services WHERE order_id=? AND service_id=?',
                                 (order_id, service_id)).fetchone()
        if duplicate:
            raise ValueError('service already added to this order')
        conn.execute('INSERT INTO order_services(order_id,service_id,hours_worked,final_price) VALUES (?,?,?,?)',
                     (order_id,service_id,hours_worked,final_price))
        conn.execute('UPDATE service_orders SET status=? WHERE id=?', ('in_progress',order_id))


def complete_order(conn: sqlite3.Connection, order_id: int) -> None:
    require_id(order_id, 'order')
    with atomic(conn):
        status, = require_row(conn, 'SELECT status FROM service_orders WHERE id=?', (order_id,), 'order')
        if status not in ('received','in_progress'):
            raise ValueError('order cannot be completed from its current state')
        count, = conn.execute('SELECT COUNT(*) FROM order_services WHERE order_id=?', (order_id,)).fetchone()
        if count == 0:
            raise ValueError('cannot complete an order with no services')
        conn.execute('UPDATE service_orders SET status=?,completed_at=? WHERE id=?',
                     ('completed', timestamp(), order_id))


def get_order(conn: sqlite3.Connection, order_id: int) -> dict:
    require_id(order_id, 'order')
    cursor = conn.execute('SELECT id,vehicle_id,mechanic_id,received_at,completed_at,status,description '
                          'FROM service_orders WHERE id=?', (order_id,))
    row = cursor.fetchone()
    if row is None:
        raise LookupError('order does not exist')
    data = dict(zip((col[0] for col in cursor.description), row))
    rows = conn.execute('SELECT os.service_id, s.name, os.hours_worked, os.final_price '
                        'FROM order_services os JOIN services s ON s.id=os.service_id '
                        'WHERE os.order_id=? ORDER BY os.service_id', (order_id,)).fetchall()
    data['services'] = [dict(zip(('service_id','service_name','hours_worked','final_price'), line)) for line in rows]
    data['total_price'] = round(sum(line[3] for line in rows), 2)
    return data
