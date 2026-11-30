from pathlib import Path
import sqlite3
import unittest

from service import (
    ConflictError,
    NotFoundError,
    add_service_to_order,
    complete_order,
    configure_connection,
    create_order,
    get_order_details,
)

SCHEMA_FILE = Path(__file__).resolve().parent / "database" / "schema.sql"


class ServiceLayerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        configure_connection(self.conn)
        self.conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))

        self.conn.execute(
            """
            INSERT INTO customers (id, first_name, last_name, phone, email)
            VALUES (1, 'Jan', 'Kowalski', '+48 600 000 001', 'jan@example.com')
            """
        )
        self.conn.execute(
            """
            INSERT INTO vehicles (id, customer_id, brand, model, year, registration_no, vin)
            VALUES (1, 1, 'Toyota', 'Corolla', 2020, 'EL 12345', 'VIN12345678900001')
            """
        )
        self.conn.execute(
            """
            INSERT INTO mechanics (id, first_name, last_name, specialization, active)
            VALUES
                (1, 'Adam', 'Nowak', 'General', 1),
                (2, 'Piotr', 'Zieliński', 'Diagnostics', 0)
            """
        )
        self.conn.execute(
            """
            INSERT INTO services (id, name, base_price)
            VALUES
                (1, 'Oil change', 250.0),
                (2, 'Brake check', 150.0)
            """
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()

    def test_create_order_success_and_new_id(self) -> None:
        order_id = create_order(self.conn, vehicle_id=1, mechanic_id=1, description="Oil and filter")
        self.assertIsInstance(order_id, int)
        self.assertGreater(order_id, 0)

        row = self.conn.execute(
            "SELECT status, completed_at, description FROM service_orders WHERE id = ?",
            (order_id,),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["status"], "received")
        self.assertIsNone(row["completed_at"])
        self.assertEqual(row["description"], "Oil and filter")

    def test_create_order_nonexistent_vehicle_fails(self) -> None:
        before_count = self.conn.execute("SELECT COUNT(*) AS cnt FROM service_orders").fetchone()["cnt"]
        with self.assertRaises(NotFoundError):
            create_order(self.conn, vehicle_id=999, mechanic_id=1, description="Missing car")
        after_count = self.conn.execute("SELECT COUNT(*) AS cnt FROM service_orders").fetchone()["cnt"]
        self.assertEqual(before_count, after_count)

    def test_create_order_inactive_mechanic_fails_and_leaves_db_unchanged(self) -> None:
        before_orders = self.conn.execute(
            "SELECT id, vehicle_id, mechanic_id, status, description FROM service_orders ORDER BY id"
        ).fetchall()

        with self.assertRaises(ConflictError):
            create_order(self.conn, vehicle_id=1, mechanic_id=2, description="Inactive mechanic job")

        after_orders = self.conn.execute(
            "SELECT id, vehicle_id, mechanic_id, status, description FROM service_orders ORDER BY id"
        ).fetchall()
        self.assertEqual([dict(r) for r in before_orders], [dict(r) for r in after_orders])

    def test_add_service_to_completed_order_fails_and_leaves_db_unchanged(self) -> None:
        order_id = create_order(self.conn, vehicle_id=1, mechanic_id=1, description="Full service")
        add_service_to_order(self.conn, order_id=order_id, service_id=1, hours_worked=1.5, final_price=280.0)
        complete_order(self.conn, order_id=order_id)

        before_order = dict(
            self.conn.execute(
                "SELECT status, completed_at FROM service_orders WHERE id = ?",
                (order_id,),
            ).fetchone()
        )
        before_lines = [
            dict(r)
            for r in self.conn.execute(
                "SELECT order_id, service_id, hours_worked, final_price FROM order_services WHERE order_id = ?",
                (order_id,),
            ).fetchall()
        ]

        with self.assertRaises(ConflictError):
            add_service_to_order(
                self.conn,
                order_id=order_id,
                service_id=2,
                hours_worked=1.0,
                final_price=150.0,
            )

        after_order = dict(
            self.conn.execute(
                "SELECT status, completed_at FROM service_orders WHERE id = ?",
                (order_id,),
            ).fetchone()
        )
        after_lines = [
            dict(r)
            for r in self.conn.execute(
                "SELECT order_id, service_id, hours_worked, final_price FROM order_services WHERE order_id = ?",
                (order_id,),
            ).fetchall()
        ]
        self.assertEqual(before_order, after_order)
        self.assertEqual(before_lines, after_lines)

    def test_complete_order_with_no_service_lines_fails_and_leaves_db_unchanged(self) -> None:
        order_id = create_order(self.conn, vehicle_id=1, mechanic_id=1, description="Empty order")
        before_row = dict(
            self.conn.execute(
                "SELECT status, completed_at FROM service_orders WHERE id = ?",
                (order_id,),
            ).fetchone()
        )

        with self.assertRaises(ConflictError):
            complete_order(self.conn, order_id=order_id)

        after_row = dict(
            self.conn.execute(
                "SELECT status, completed_at FROM service_orders WHERE id = ?",
                (order_id,),
            ).fetchone()
        )
        self.assertEqual(before_row, after_row)
        self.assertEqual(before_row["status"], "received")
        self.assertIsNone(after_row["completed_at"])

    def test_get_order_details_returns_services_and_totals(self) -> None:
        order_id = create_order(self.conn, vehicle_id=1, mechanic_id=1, description="Diagnostics and oil")
        add_service_to_order(self.conn, order_id=order_id, service_id=1, hours_worked=1.0, final_price=250.0)
        add_service_to_order(self.conn, order_id=order_id, service_id=2, hours_worked=0.5, final_price=150.0)

        details = get_order_details(self.conn, order_id)
        self.assertEqual(details["id"], order_id)
        self.assertEqual(details["status"], "in_progress")
        self.assertEqual(len(details["services"]), 2)
        self.assertEqual(details["total_hours"], 1.5)
        self.assertEqual(details["total_price"], 400.0)


if __name__ == "__main__":
    unittest.main()
