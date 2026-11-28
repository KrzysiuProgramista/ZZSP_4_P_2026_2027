
from pathlib import Path
import sqlite3
import unittest

import service

SCHEMA_PATH = Path(__file__).parent / "database" / "schema.sql"


class TestServiceLayer(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")

        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        self.conn.executescript(schema_sql)
        self.conn.execute("PRAGMA foreign_keys = ON;")

        
        with self.conn:
            self.conn.execute(
                "INSERT INTO customers (id, first_name, last_name, phone, email) "
                "VALUES (1, 'Jan', 'Kowalski', '+48 500 000 001', 'jan@example.com');"
            )
            self.conn.execute(
                "INSERT INTO vehicles (id, customer_id, brand, model, year, registration_no, vin) "
                "VALUES (1, 1, 'Toyota', 'Corolla', 2020, 'EL 12345', 'JTDEPRAE0LJ100001');"
            )
            self.conn.execute(
                "INSERT INTO mechanics (id, first_name, last_name, specialization, active) "
                "VALUES (1, 'Adam', 'Mazur', 'General', 1);"
            )
            self.conn.execute(
                "INSERT INTO mechanics (id, first_name, last_name, specialization, active) "
                "VALUES (2, 'Robert', 'Król', 'Engine', 0);"
            )
            self.conn.execute(
                "INSERT INTO services (id, name, base_price) "
                "VALUES (1, 'Oil change', 250.00);"
            )

    def tearDown(self) -> None:
        self.conn.close()

    def test_1_create_valid_order_receives_new_id(self) -> None:
        order_id = service.create_order(
            self.conn, vehicle_id=1, mechanic_id=1, description="Routine oil service"
        )
        self.assertIsInstance(order_id, int)
        self.assertGreater(order_id, 0)

        row = self.conn.execute(
            "SELECT * FROM service_orders WHERE id = ?;", (order_id,)
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["status"], "received")
        self.assertIsNone(row["completed_at"])

    def test_2_create_order_nonexistent_vehicle_fails(self) -> None:
        before_count = self.conn.execute(
            "SELECT COUNT(*) AS cnt FROM service_orders;"
        ).fetchone()["cnt"]

        with self.assertRaises(LookupError):
            service.create_order(
                self.conn, vehicle_id=999, mechanic_id=1, description="Unknown car"
            )

        after_count = self.conn.execute(
            "SELECT COUNT(*) AS cnt FROM service_orders;"
        ).fetchone()["cnt"]
        self.assertEqual(before_count, after_count)

    def test_3_create_order_inactive_mechanic_fails(self) -> None:
        before_count = self.conn.execute(
            "SELECT COUNT(*) AS cnt FROM service_orders;"
        ).fetchone()["cnt"]

        with self.assertRaises(ValueError):
            service.create_order(
                self.conn, vehicle_id=1, mechanic_id=2, description="Assigned to inactive"
            )

        after_count = self.conn.execute(
            "SELECT COUNT(*) AS cnt FROM service_orders;"
        ).fetchone()["cnt"]
        self.assertEqual(before_count, after_count)

    def test_4_add_service_to_completed_order_fails_and_leaves_db_unchanged(self) -> None:
        order_id = service.create_order(
            self.conn, vehicle_id=1, mechanic_id=1, description="Full service"
        )
        service.add_service_to_order(
            self.conn, order_id=order_id, service_id=1, hours_worked=1.5, final_price=280.0
        )
        service.complete_order(self.conn, order_id=order_id)

      
        with self.conn:
            self.conn.execute(
                "INSERT INTO services (id, name, base_price) VALUES (2, 'Diagnostics', 150.0);"
            )

        before_lines = self.conn.execute(
            "SELECT COUNT(*) AS cnt FROM order_services WHERE order_id = ?;", (order_id,)
        ).fetchone()["cnt"]
        before_status = self.conn.execute(
            "SELECT status FROM service_orders WHERE id = ?;", (order_id,)
        ).fetchone()["status"]

        with self.assertRaises(ValueError):
            service.add_service_to_order(
                self.conn, order_id=order_id, service_id=2, hours_worked=1.0, final_price=150.0
            )

        after_lines = self.conn.execute(
            "SELECT COUNT(*) AS cnt FROM order_services WHERE order_id = ?;", (order_id,)
        ).fetchone()["cnt"]
        after_status = self.conn.execute(
            "SELECT status FROM service_orders WHERE id = ?;", (order_id,)
        ).fetchone()["status"]

        self.assertEqual(before_lines, after_lines)
        self.assertEqual(before_status, "completed")
        self.assertEqual(after_status, "completed")

    def test_5_complete_order_without_services_fails_and_leaves_db_unchanged(self) -> None:
        order_id = service.create_order(
            self.conn, vehicle_id=1, mechanic_id=1, description="Empty order"
        )

        before_row = self.conn.execute(
            "SELECT status, completed_at FROM service_orders WHERE id = ?;", (order_id,)
        ).fetchone()

        with self.assertRaises(ValueError):
            service.complete_order(self.conn, order_id=order_id)

        after_row = self.conn.execute(
            "SELECT status, completed_at FROM service_orders WHERE id = ?;", (order_id,)
        ).fetchone()

        self.assertEqual(before_row["status"], "received")
        self.assertEqual(after_row["status"], "received")
        self.assertIsNone(after_row["completed_at"])

    def test_6_duplicate_service_on_same_order_fails(self) -> None:
        order_id = service.create_order(
            self.conn, vehicle_id=1, mechanic_id=1, description="Duplicate test"
        )
        service.add_service_to_order(
            self.conn, order_id=order_id, service_id=1, hours_worked=1.0, final_price=250.0
        )

        with self.assertRaises(ValueError):
            service.add_service_to_order(
                self.conn, order_id=order_id, service_id=1, hours_worked=1.0, final_price=250.0
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
