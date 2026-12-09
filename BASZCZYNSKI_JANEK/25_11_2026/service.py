from contextlib import contextmanager
from pathlib import Path
import sqlite3  
from typing import Any, Union


def getConnection(dbPath: Union[str, Path]) -> sqlite3.Connection:
    conn = sqlite3.connect(dbPath, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def transactionScope(conn: sqlite3.Connection):
    if conn.in_transaction:
        conn.execute("SAVEPOINT serviceTx")
        try:
            yield
        except Exception:
            conn.execute("ROLLBACK TO SAVEPOINT serviceTx")
            conn.execute("RELEASE SAVEPOINT serviceTx")
            raise
        else:
            conn.execute("RELEASE SAVEPOINT serviceTx")
    else:
        conn.execute("BEGIN")
        try:
            yield
        except Exception:
            conn.execute("ROLLBACK")
            raise
        else:
            conn.execute("COMMIT")


def validatePositiveNumber(
    value: float,
    fieldName: str,
    allowZero: bool = False,
) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{fieldName} must be a number.")
    if allowZero:
        if value < 0:
            raise ValueError(f"{fieldName} must not be negative.")
    else:
        if value <= 0:
            raise ValueError(f"{fieldName} must be greater than 0.")


def createOrder(
    conn: sqlite3.Connection,
    vehicleId: int,
    mechanicId: int,
    description: str,
) -> int:
    if not isinstance(description, str) or not description.strip():
        raise ValueError("Order description must be a non-empty string.")

    with transactionScope(conn):
        vehicleRow = conn.execute(
            "SELECT id FROM vehicles WHERE id = ?",
            (vehicleId,),
        ).fetchone()
        if vehicleRow is None:
            raise LookupError(f"Vehicle with id {vehicleId} was not found.")

        mechanicRow = conn.execute(
            "SELECT active FROM mechanics WHERE id = ?",
            (mechanicId,),
        ).fetchone()
        if mechanicRow is None:
            raise LookupError(f"Mechanic with id {mechanicId} was not found.")
        if mechanicRow[0] != 1:
            raise ValueError(f"Mechanic with id {mechanicId} is not active.")

        cursor = conn.execute(
            """
            INSERT INTO service_orders (
                vehicle_id,
                mechanic_id,
                received_at,
                completed_at,
                status,
                description
            )
            VALUES (?, ?, datetime('now'), NULL, 'received', ?)
            """,
            (vehicleId, mechanicId, description.strip()),
        )
        return int(cursor.lastrowid)


def addServiceToOrder(
    conn: sqlite3.Connection,
    orderId: int,
    serviceId: int,
    hoursWorked: float,
    finalPrice: float,
) -> None:
    validatePositiveNumber(hoursWorked, "hoursWorked", allowZero=False)
    validatePositiveNumber(finalPrice, "finalPrice", allowZero=True)

    with transactionScope(conn):
        orderRow = conn.execute(
            "SELECT status FROM service_orders WHERE id = ?",
            (orderId,),
        ).fetchone()
        if orderRow is None:
            raise LookupError(f"Service order with id {orderId} was not found.")

        status = orderRow[0]
        if status in ("completed", "cancelled"):
            raise ValueError(
                f"Cannot add services to order {orderId} because its status is '{status}'."
            )

        serviceRow = conn.execute(
            "SELECT id FROM services WHERE id = ?",
            (serviceId,),
        ).fetchone()
        if serviceRow is None:
            raise LookupError(f"Service with id {serviceId} was not found.")

        existingLine = conn.execute(
            "SELECT 1 FROM order_services WHERE order_id = ? AND service_id = ?",
            (orderId, serviceId),
        ).fetchone()
        if existingLine is not None:
            raise ValueError(
                f"Service {serviceId} is already assigned to order {orderId}."
            )

        conn.execute(
            """
            INSERT INTO order_services (order_id, service_id, hours_worked, final_price)
            VALUES (?, ?, ?, ?)
            """,
            (orderId, serviceId, float(hoursWorked), float(finalPrice)),
        )

        conn.execute(
            "UPDATE service_orders SET status = 'in_progress' WHERE id = ?",
            (orderId,),
        )


def completeOrder(conn: sqlite3.Connection, orderId: int) -> None:
    with transactionScope(conn):
        orderRow = conn.execute(
            "SELECT status FROM service_orders WHERE id = ?",
            (orderId,),
        ).fetchone()
        if orderRow is None:
            raise LookupError(f"Service order with id {orderId} was not found.")

        status = orderRow[0]
        if status in ("completed", "cancelled"):
            raise ValueError(
                f"Cannot complete order {orderId} because its status is '{status}'."
            )

        lineCountRow = conn.execute(
            "SELECT COUNT(*) FROM order_services WHERE order_id = ?",
            (orderId,),
        ).fetchone()
        if lineCountRow[0] == 0:
            raise ValueError(
                f"Cannot complete order {orderId} because it has no service lines."
            )

        conn.execute(
            """
            UPDATE service_orders
            SET status = 'completed',
                completed_at = datetime('now')
            WHERE id = ?
            """,
            (orderId,),
        )


def getOrder(conn: sqlite3.Connection, orderId: int) -> dict[str, Any]:
    orderRow = conn.execute(
        """
        SELECT
            so.id,
            so.vehicle_id,
            so.mechanic_id,
            so.received_at,
            so.completed_at,
            so.status,
            so.description,
            c.first_name || ' ' || c.last_name AS customer_name,
            v.brand || ' ' || v.model || ' (' || v.registration_no || ')' AS vehicle_info,
            m.first_name || ' ' || m.last_name AS mechanic_name
        FROM service_orders AS so
        JOIN vehicles AS v ON so.vehicle_id = v.id
        JOIN customers AS c ON v.customer_id = c.id
        JOIN mechanics AS m ON so.mechanic_id = m.id
        WHERE so.id = ?
        """,
        (orderId,),
    ).fetchone()
    if orderRow is None:
        raise LookupError(f"Service order with id {orderId} was not found.")

    lineRows = conn.execute(
        """
        SELECT
            os.service_id,
            s.name,
            os.hours_worked,
            os.final_price
        FROM order_services AS os
        JOIN services AS s ON os.service_id = s.id
        WHERE os.order_id = ?
        ORDER BY os.service_id ASC
        """,
        (orderId,),
    ).fetchall()

    services = [
        {
            "serviceId": row[0],
            "serviceName": row[1],
            "hoursWorked": float(row[2]),
            "finalPrice": float(row[3]),
        }
        for row in lineRows
    ]
    totalValue = round(sum(item["finalPrice"] for item in services), 2)

    return {
        "id": orderRow[0],
        "vehicleId": orderRow[1],
        "mechanicId": orderRow[2],
        "receivedAt": orderRow[3],
        "completedAt": orderRow[4],
        "status": orderRow[5],
        "description": orderRow[6],
        "customerName": orderRow[7],
        "vehicleInfo": orderRow[8],
        "mechanicName": orderRow[9],
        "totalValue": totalValue,
        "services": services,
    }