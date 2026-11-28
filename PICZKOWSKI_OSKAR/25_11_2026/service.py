"""Service layer for the Automotive Service Management System.

Contains pure business logic using Python's built-in sqlite3 library.
"""

from datetime import datetime, timezone
import sqlite3
from typing import Any


def get_connection(db_path: str = "workshop.db") -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys enabled and Row factory."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _utc_now_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def create_order(
    conn: sqlite3.Connection,
    vehicle_id: int,
    mechanic_id: int,
    description: str,
) -> int:
    """Create a new service order with status 'received'.

    Raises:
        LookupError: If the vehicle or mechanic does not exist.
        ValueError: If the mechanic is inactive or description is empty.
    """
    if not description or not description.strip():
        raise ValueError("Order description cannot be empty.")

    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        with conn:
            vehicle = conn.execute(
                "SELECT id FROM vehicles WHERE id = ?;",
                (vehicle_id,),
            ).fetchone()
            if vehicle is None:
                raise LookupError(f"Vehicle with id {vehicle_id} does not exist.")

            mechanic = conn.execute(
                "SELECT id, active FROM mechanics WHERE id = ?;",
                (mechanic_id,),
            ).fetchone()
            if mechanic is None:
                raise LookupError(f"Mechanic with id {mechanic_id} does not exist.")
            if mechanic["active"] != 1:
                raise ValueError(f"Mechanic with id {mechanic_id} is inactive.")

            received_at = _utc_now_str()
            cursor = conn.execute(
                """
                INSERT INTO service_orders (
                    vehicle_id, mechanic_id, received_at, completed_at, status, description
                )
                VALUES (?, ?, ?, NULL, 'received', ?);
                """,
                (vehicle_id, mechanic_id, received_at, description.strip()),
            )
            return int(cursor.lastrowid)
    except Exception:
        raise


def add_service_to_order(
    conn: sqlite3.Connection,
    order_id: int,
    service_id: int,
    hours_worked: float,
    final_price: float,
) -> None:
    """Assign a service line to an existing order and set status to 'in_progress'.

    Raises:
        LookupError: If the order or service does not exist.
        ValueError: If hours_worked <= 0, final_price < 0, order is completed/cancelled,
                    or the service is already assigned to the order.
    """
    if hours_worked <= 0:
        raise ValueError("hours_worked must be greater than 0.")
    if final_price < 0:
        raise ValueError("final_price cannot be negative.")

    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        with conn:
            order = conn.execute(
                "SELECT id, status FROM service_orders WHERE id = ?;",
                (order_id,),
            ).fetchone()
            if order is None:
                raise LookupError(f"Service order with id {order_id} does not exist.")
            if order["status"] in ("completed", "cancelled"):
                raise ValueError(
                    f"Cannot add services to order {order_id} with status '{order['status']}'."
                )

            service = conn.execute(
                "SELECT id FROM services WHERE id = ?;",
                (service_id,),
            ).fetchone()
            if service is None:
                raise LookupError(f"Service with id {service_id} does not exist.")

            existing = conn.execute(
                "SELECT 1 FROM order_services WHERE order_id = ? AND service_id = ?;",
                (order_id, service_id),
            ).fetchone()
            if existing is not None:
                raise ValueError(
                    f"Service {service_id} is already assigned to order {order_id}."
                )

            conn.execute(
                """
                INSERT INTO order_services (order_id, service_id, hours_worked, final_price)
                VALUES (?, ?, ?, ?);
                """,
                (order_id, service_id, hours_worked, final_price),
            )

            conn.execute(
                "UPDATE service_orders SET status = 'in_progress' WHERE id = ?;",
                (order_id,),
            )
    except Exception:
        raise


def complete_order(conn: sqlite3.Connection, order_id: int) -> None:
    """Mark an order as 'completed' and set completed_at to the current timestamp.

    Raises:
        LookupError: If the order does not exist.
        ValueError: If the order is already completed/cancelled or has no service lines.
    """
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        with conn:
            order = conn.execute(
                "SELECT id, status FROM service_orders WHERE id = ?;",
                (order_id,),
            ).fetchone()
            if order is None:
                raise LookupError(f"Service order with id {order_id} does not exist.")
            if order["status"] in ("completed", "cancelled"):
                raise ValueError(
                    f"Order {order_id} cannot be completed from status '{order['status']}'."
                )

            service_count_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM order_services WHERE order_id = ?;",
                (order_id,),
            ).fetchone()
            if service_count_row["cnt"] == 0:
                raise ValueError(
                    f"Order {order_id} cannot be completed because it has no service lines."
                )

            completed_at = _utc_now_str()
            conn.execute(
                """
                UPDATE service_orders
                SET status = 'completed', completed_at = ?
                WHERE id = ?;
                """,
                (completed_at, order_id),
            )
    except Exception:
        raise


def get_order_details(conn: sqlite3.Connection, order_id: int) -> dict[str, Any]:
    """Fetch full details of a service order along with its assigned services.

    Raises:
        LookupError: If the order does not exist.
    """
    conn.execute("PRAGMA foreign_keys = ON;")

    order = conn.execute(
        """
        SELECT id, vehicle_id, mechanic_id, received_at, completed_at, status, description
        FROM service_orders
        WHERE id = ?;
        """,
        (order_id,),
    ).fetchone()

    if order is None:
        raise LookupError(f"Service order with id {order_id} does not exist.")

    rows = conn.execute(
        """
        SELECT
            os.service_id,
            s.name AS service_name,
            os.hours_worked,
            os.final_price
        FROM order_services os
        JOIN services s ON os.service_id = s.id
        WHERE os.order_id = ?
        ORDER BY os.service_id ASC;
        """,
        (order_id,),
    ).fetchall()

    services = [
        {
            "service_id": row["service_id"],
            "service_name": row["service_name"],
            "hours_worked": row["hours_worked"],
            "final_price": row["final_price"],
        }
        for row in rows
    ]

    total_price = sum(item["final_price"] for item in services)

    return {
        "id": order["id"],
        "vehicle_id": order["vehicle_id"],
        "mechanic_id": order["mechanic_id"],
        "received_at": order["received_at"],
        "completed_at": order["completed_at"],
        "status": order["status"],
        "description": order["description"],
        "services": services,
        "total_price": total_price,
    }
