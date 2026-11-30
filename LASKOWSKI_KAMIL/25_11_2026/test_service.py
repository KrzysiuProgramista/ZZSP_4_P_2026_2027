from pathlib import Path
import sqlite3
import pytest

import service

SCHEMA_PATH = Path(__file__).parent / "database" / "schema.sql"


@pytest.fixture
def db_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)

    conn.execute(
        """
        INSERT INTO customers (id, first_name, last_name, phone, email)
        VALUES (1, 'Jan', 'Kowalski', '+48 500 000 001', 'jan@example.com')
        """
    )
    conn.execute(
        """
        INSERT INTO vehicles (id, customer_id, brand, model, year, registration_no, vin)
        VALUES (1, 1, 'Toyota', 'Corolla', 2020, 'EL 12345', 'JTDEPRAE0LJ100001')
        """
    )
    conn.execute(
        """
        INSERT INTO mechanics (id, first_name, last_name, specialization, active)
        VALUES
            (1, 'Adam', 'Mazur', 'General mechanics', 1),
            (2, 'Robert', 'Król', 'Engine repairs', 0)
        """
    )
    conn.execute(
        """
        INSERT INTO services (id, name, base_price)
        VALUES
            (1, 'Oil change', 280.00),
            (2, 'Brake inspection', 150.00)
        """
    )
    conn.commit()

    yield conn
    conn.close()


def test_create_valid_order_returns_new_id(db_conn: sqlite3.Connection) -> None:
    order_id = service.create_order(
        conn=db_conn,
        vehicle_id=1,
        mechanic_id=1,
        description="Routine oil service",
    )

    assert isinstance(order_id, int)
    assert order_id > 0

    row = db_conn.execute(
        "SELECT * FROM service_orders WHERE id = ?", (order_id,)
    ).fetchone()
    assert row is not None
    assert row["vehicle_id"] == 1
    assert row["mechanic_id"] == 1
    assert row["status"] == "received"
    assert row["received_at"] is not None
    assert row["completed_at"] is None


def test_create_order_nonexistent_vehicle_fails(db_conn: sqlite3.Connection) -> None:
    before_count = db_conn.execute("SELECT COUNT(*) FROM service_orders").fetchone()[0]

    with pytest.raises(LookupError):
        service.create_order(
            conn=db_conn,
            vehicle_id=999,
            mechanic_id=1,
            description="Check engine light",
        )

    after_count = db_conn.execute("SELECT COUNT(*) FROM service_orders").fetchone()[0]
    assert after_count == before_count


def test_create_order_inactive_mechanic_fails(db_conn: sqlite3.Connection) -> None:
    before_count = db_conn.execute("SELECT COUNT(*) FROM service_orders").fetchone()[0]

    with pytest.raises(ValueError):
        service.create_order(
            conn=db_conn,
            vehicle_id=1,
            mechanic_id=2,
            description="Engine diagnostics",
        )

    after_count = db_conn.execute("SELECT COUNT(*) FROM service_orders").fetchone()[0]
    assert after_count == before_count


def test_add_service_to_completed_order_fails_and_leaves_db_unchanged(
    db_conn: sqlite3.Connection,
) -> None:
    order_id = service.create_order(db_conn, 1, 1, "Oil change")
    service.add_service_to_order(db_conn, order_id, service_id=1, hours_worked=1.0, final_price=280.0)
    service.complete_order(db_conn, order_id)

    order_before = dict(
        db_conn.execute("SELECT * FROM service_orders WHERE id = ?", (order_id,)).fetchone()
    )
    lines_before = [
        dict(r)
        for r in db_conn.execute(
            "SELECT * FROM order_services WHERE order_id = ?", (order_id,)
        ).fetchall()
    ]

    with pytest.raises(ValueError):
        service.add_service_to_order(
            db_conn, order_id, service_id=2, hours_worked=0.5, final_price=150.0
        )

    order_after = dict(
        db_conn.execute("SELECT * FROM service_orders WHERE id = ?", (order_id,)).fetchone()
    )
    lines_after = [
        dict(r)
        for r in db_conn.execute(
            "SELECT * FROM order_services WHERE order_id = ?", (order_id,)
        ).fetchall()
    ]

    assert order_after == order_before
    assert lines_after == lines_before


def test_complete_order_with_no_services_fails_and_leaves_db_unchanged(
    db_conn: sqlite3.Connection,
) -> None:
    order_id = service.create_order(db_conn, 1, 1, "Empty order")

    order_before = dict(
        db_conn.execute("SELECT * FROM service_orders WHERE id = ?", (order_id,)).fetchone()
    )

    with pytest.raises(ValueError):
        service.complete_order(db_conn, order_id)

    order_after = dict(
        db_conn.execute("SELECT * FROM service_orders WHERE id = ?", (order_id,)).fetchone()
    )

    assert order_after == order_before
    assert order_after["status"] == "received"
    assert order_after["completed_at"] is None