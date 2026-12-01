import sqlite3
import unittest

import service


class TestWorkshopService(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("PRAGMA foreign_keys = ON;")

        with open("database/schema.sql", "r", encoding="utf-8") as f:
            self.conn.executescript(f.read())

        self.conn.execute(
            "INSERT INTO customers (id, first_name, last_name, phone, email) VALUES (1, 'Jan', 'Kowalski', '123456789', NULL);"
        )
        self.conn.execute(
            "INSERT INTO vehicles (id, customer_id, brand, model, year, registration_no, vin) VALUES (1, 1, 'Toyota', 'Corolla', 2020, 'EL12345', 'VIN0001');"
        )
        self.conn.execute(
            "INSERT INTO mechanics (id, first_name, last_name, specialization, active) VALUES (1, 'Adam', 'Nowak', 'General', 1);"
        )
        self.conn.execute(
            "INSERT INTO mechanics (id, first_name, last_name, specialization, active) VALUES (2, 'Piotr', 'Zly', 'Engine', 0);"
        )
        self.conn.execute(
            "INSERT INTO services (id, name, base_price) VALUES (1, 'Oil change', 200.0);"
        )
        self.conn.execute(
            "INSERT INTO services (id, name, base_price) VALUES (2, 'Brake check', 150.0);"
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_1_create_valid_order(self):
        order_id = service.create_order(self.conn, 1, 1, "Oil change needed")
        self.assertIsInstance(order_id, int)
        self.assertGreater(order_id, 0)

        row = self.conn.execute(
            "SELECT status, completed_at FROM service_orders WHERE id = ?;",
            (order_id,),
        ).fetchone()
        self.assertEqual(row[0], "received")
        self.assertIsNone(row[1])

    def test_2_create_order_missing_vehicle_fails(self):
        count_before = self.conn.execute("SELECT COUNT(*) FROM service_orders;").fetchone()[0]

        with self.assertRaises(LookupError):
            service.create_order(self.conn, 999, 1, "Missing vehicle")

        count_after = self.conn.execute("SELECT COUNT(*) FROM service_orders;").fetchone()[0]
        self.assertEqual(count_before, count_after)

    def test_3_create_order_inactive_mechanic_fails(self):
        count_before = self.conn.execute("SELECT COUNT(*) FROM service_orders;").fetchone()[0]

        with self.assertRaises(ValueError):
            service.create_order(self.conn, 1, 2, "Inactive mechanic")

        count_after = self.conn.execute("SELECT COUNT(*) FROM service_orders;").fetchone()[0]
        self.assertEqual(count_before, count_after)

    def test_4_add_service_to_completed_order_fails(self):
        order_id = service.create_order(self.conn, 1, 1, "Routine check")
        service.add_service_to_order(self.conn, order_id, 1, 1.0, 200.0)
        service.complete_order(self.conn, order_id)

        rows_before = self.conn.execute(
            "SELECT COUNT(*) FROM order_services WHERE order_id = ?;", (order_id,)
        ).fetchone()[0]
        status_before = self.conn.execute(
            "SELECT status FROM service_orders WHERE id = ?;", (order_id,)
        ).fetchone()[0]

        with self.assertRaises(ValueError):
            service.add_service_to_order(self.conn, order_id, 2, 1.0, 150.0)

        rows_after = self.conn.execute(
            "SELECT COUNT(*) FROM order_services WHERE order_id = ?;", (order_id,)
        ).fetchone()[0]
        status_after = self.conn.execute(
            "SELECT status FROM service_orders WHERE id = ?;", (order_id,)
        ).fetchone()[0]

        self.assertEqual(rows_before, rows_after)
        self.assertEqual(status_before, status_after)

    def test_5_complete_order_with_no_services_fails(self):
        order_id = service.create_order(self.conn, 1, 1, "Empty order")

        with self.assertRaises(ValueError):
            service.complete_order(self.conn, order_id)

        row = self.conn.execute(
            "SELECT status, completed_at FROM service_orders WHERE id = ?;",
            (order_id,),
        ).fetchone()
        self.assertEqual(row[0], "received")
        self.assertIsNone(row[1])


if __name__ == "__main__":
    unittest.main()