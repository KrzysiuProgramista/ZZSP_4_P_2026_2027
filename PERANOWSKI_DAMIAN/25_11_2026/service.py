import sqlite3


def get_connection(db_path: str = "workshop.db") -> sqlite3.Connection:
    """Open a SQLite connection with foreign-key enforcement enabled."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_order(
    conn: sqlite3.Connection,
    vehicle_id: int,
    mechanic_id: int,
    description: str,
) -> int:
    if not description or not description.strip():
        raise ValueError("Order description cannot be empty.")

    cursor = conn.cursor()

    cursor.execute("SELECT id FROM vehicles WHERE id = ?;", (vehicle_id,))
    if cursor.fetchone() is None:
        raise LookupError(f"Vehicle with id {vehicle_id} does not exist.")

    cursor.execute("SELECT active FROM mechanics WHERE id = ?;", (mechanic_id,))
    mechanic = cursor.fetchone()
    if mechanic is None:
        raise LookupError(f"Mechanic with id {mechanic_id} does not exist.")
    if mechanic[0] != 1:
        raise ValueError(f"Mechanic with id {mechanic_id} is not active.")

    try:
        cursor.execute(
            """
            INSERT INTO service_orders
                (vehicle_id, mechanic_id, received_at, completed_at, status, description)
            VALUES
                (?, ?, datetime('now'), NULL, 'received', ?);
            """,
            (vehicle_id, mechanic_id, description.strip()),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise


def add_service_to_order(
    conn: sqlite3.Connection,
    order_id: int,
    service_id: int,
    hours_worked: float,
    final_price: float,
) -> None:
    if hours_worked <= 0:
        raise ValueError("hours_worked must be greater than 0.")
    if final_price < 0:
        raise ValueError("final_price must not be negative.")

    cursor = conn.cursor()

    cursor.execute("SELECT status FROM service_orders WHERE id = ?;", (order_id,))
    order = cursor.fetchone()
    if order is None:
        raise LookupError(f"Service order with id {order_id} does not exist.")
    if order[0] in ("completed", "cancelled"):
        raise ValueError(f"Cannot add services to a {order[0]} order.")

    cursor.execute("SELECT id FROM services WHERE id = ?;", (service_id,))
    if cursor.fetchone() is None:
        raise LookupError(f"Service with id {service_id} does not exist.")

    cursor.execute(
        "SELECT 1 FROM order_services WHERE order_id = ? AND service_id = ?;",
        (order_id, service_id),
    )
    if cursor.fetchone() is not None:
        raise ValueError("This service is already added to the order.")

    try:
        cursor.execute(
            """
            INSERT INTO order_services (order_id, service_id, hours_worked, final_price)
            VALUES (?, ?, ?, ?);
            """,
            (order_id, service_id, hours_worked, final_price),
        )
        cursor.execute(
            "UPDATE service_orders SET status = 'in_progress' WHERE id = ?;",
            (order_id,),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def complete_order(conn: sqlite3.Connection, order_id: int) -> None:
    cursor = conn.cursor()

    cursor.execute("SELECT status FROM service_orders WHERE id = ?;", (order_id,))
    order = cursor.fetchone()
    if order is None:
        raise LookupError(f"Service order with id {order_id} does not exist.")
    if order[0] in ("completed", "cancelled"):
        raise ValueError(f"Order is already {order[0]}.")

    cursor.execute(
        "SELECT COUNT(*) FROM order_services WHERE order_id = ?;",
        (order_id,),
    )
    service_count = cursor.fetchone()[0]
    if service_count == 0:
        raise ValueError("Cannot complete an order with no service lines.")

    try:
        cursor.execute(
            """
            UPDATE service_orders
            SET status = 'completed', completed_at = datetime('now')
            WHERE id = ?;
            """,
            (order_id,),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def get_order(conn: sqlite3.Connection, order_id: int) -> dict:
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, vehicle_id, mechanic_id, received_at, completed_at, status, description
        FROM service_orders
        WHERE id = ?;
        """,
        (order_id,),
    )
    row = cursor.fetchone()
    if row is None:
        raise LookupError(f"Service order with id {order_id} does not exist.")

    cursor.execute(
        """
        SELECT os.service_id, s.name, os.hours_worked, os.final_price
        FROM order_services os
        JOIN services s ON os.service_id = s.id
        WHERE os.order_id = ?
        ORDER BY os.service_id;
        """,
        (order_id,),
    )
    service_rows = cursor.fetchall()

    services = []
    for s_row in service_rows:
        services.append(
            {
                "service_id": s_row[0],
                "service_name": s_row[1],
                "hours_worked": s_row[2],
                "final_price": s_row[3],
            }
        )

    return {
        "id": row[0],
        "vehicle_id": row[1],
        "mechanic_id": row[2],
        "received_at": row[3],
        "completed_at": row[4],
        "status": row[5],
        "description": row[6],
        "services": services,
    }