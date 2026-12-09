from pathlib import Path
import sqlite3
import unittest

from service import addServiceToOrder, completeOrder, createOrder


class ServiceLayerTests(unittest.TestCase):
    def setUp(self) -> None:
        schemaPath = Path(__file__).resolve().parent  / "schema.sql"
        schemaSql = schemaPath.read_text(encoding="utf-8")

        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.conn.executescript(schemaSql)

        self.conn.execute(
            """
            INSERT INTO customers (id, first_name, last_name, phone, email)
            VALUES (1, 'Anna', 'Kowalska', '+48 501 100 102', 'anna@example.com')
            """
        )
        self.conn.execute(
            """
            INSERT INTO vehicles (id, customer_id, brand, model, year, registration_no, vin)
            VALUES (1, 1, 'Toyota', 'Corolla', 2020, 'EL 2001A', 'JTDEPRAE0LJ100003')
            """
        )
        self.conn.execute(
            """
            INSERT INTO mechanics (id, first_name, last_name, specialization, active)
            VALUES
                (1, 'Adam', 'Mazur', 'General mechanics', 1),
                (2, 'Robert', 'Król', 'Engine repairs', 0)
            """
        )
        self.conn.execute(
            """
            INSERT INTO services (id, name, base_price)
            VALUES
                (1, 'Engine oil and filter change', 280.00),
                (2, 'Brake pads replacement', 620.00)
            """
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()

    def testCreateValidOrder(self) -> None:
        orderId = createOrder(
            self.conn,
            vehicleId=1,
            mechanicId=1,
            description="Routine oil service",
        )
        secondOrderId = createOrder(
            self.conn,
            vehicleId=1,
            mechanicId=1,
            description="Follow-up inspection",
        )

        self.assertIsInstance(orderId, int)
        self.assertGreater(orderId, 0)
        self.assertGreater(secondOrderId, orderId)

        row = self.conn.execute(
            """
            SELECT vehicle_id, mechanic_id, received_at, completed_at, status, description
            FROM service_orders
            WHERE id = ?
            """,
            (orderId,),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], 1)
        self.assertEqual(row[1], 1)
        self.assertIsNotNone(row[2])
        self.assertIsNone(row[3])
        self.assertEqual(row[4], "received")
        self.assertEqual(row[5], "Routine oil service")

    def testCreateOrderNonExistentVehicleFails(self) -> None:
        countBefore = self.conn.execute(
            "SELECT COUNT(*) FROM service_orders"
        ).fetchone()[0]

        with self.assertRaises(LookupError):
            createOrder(
                self.conn,
                vehicleId=999,
                mechanicId=1,
                description="Unknown vehicle check",
            )

        countAfter = self.conn.execute(
            "SELECT COUNT(*) FROM service_orders"
        ).fetchone()[0]
        self.assertEqual(countAfter, countBefore)

    def testCreateOrderInactiveMechanicFails(self) -> None:
        countBefore = self.conn.execute(
            "SELECT COUNT(*) FROM service_orders"
        ).fetchone()[0]

        with self.assertRaises(ValueError):
            createOrder(
                self.conn,
                vehicleId=1,
                mechanicId=2,
                description="Engine repair",
            )

        countAfter = self.conn.execute(
            "SELECT COUNT(*) FROM service_orders"
        ).fetchone()[0]
        self.assertEqual(countAfter, countBefore)

    def testAddServiceToCompletedOrderFails(self) -> None:
        orderId = createOrder(
            self.conn,
            vehicleId=1,
            mechanicId=1,
            description="Oil and filter service",
        )
        addServiceToOrder(
            self.conn,
            orderId=orderId,
            serviceId=1,
            hoursWorked=1.5,
            finalPrice=280.00,
        )
        completeOrder(self.conn, orderId=orderId)

        orderBefore = self.conn.execute(
            "SELECT status, completed_at FROM service_orders WHERE id = ?",
            (orderId,),
        ).fetchone()
        linesBefore = self.conn.execute(
            """
            SELECT order_id, service_id, hours_worked, final_price
            FROM order_services
            WHERE order_id = ?
            ORDER BY service_id ASC
            """,
            (orderId,),
        ).fetchall()

        with self.assertRaises(ValueError):
            addServiceToOrder(
                self.conn,
                orderId=orderId,
                serviceId=2,
                hoursWorked=2.0,
                finalPrice=620.00,
            )

        orderAfter = self.conn.execute(
            "SELECT status, completed_at FROM service_orders WHERE id = ?",
            (orderId,),
        ).fetchone()
        linesAfter = self.conn.execute(
            """
            SELECT order_id, service_id, hours_worked, final_price
            FROM order_services
            WHERE order_id = ?
            ORDER BY service_id ASC
            """,
            (orderId,),
        ).fetchall()

        self.assertEqual(orderAfter, orderBefore)
        self.assertEqual(linesAfter, linesBefore)

    def testCompleteOrderWithNoServicesFails(self) -> None:
        orderId = createOrder(
            self.conn,
            vehicleId=1,
            mechanicId=1,
            description="Empty order test",
        )

        orderBefore = self.conn.execute(
            "SELECT status, completed_at FROM service_orders WHERE id = ?",
            (orderId,),
        ).fetchone()

        with self.assertRaises(ValueError):
            completeOrder(self.conn, orderId=orderId)

        orderAfter = self.conn.execute(
            "SELECT status, completed_at FROM service_orders WHERE id = ?",
            (orderId,),
        ).fetchone()
        lineCountAfter = self.conn.execute(
            "SELECT COUNT(*) FROM order_services WHERE order_id = ?",
            (orderId,),
        ).fetchone()[0]

        self.assertEqual(orderAfter, orderBefore)
        self.assertEqual(orderAfter[0], "received")
        self.assertIsNone(orderAfter[1])
        self.assertEqual(lineCountAfter, 0)

    def testAddDuplicateServiceLeavesOrderUnchanged(self) -> None:
        orderId = createOrder(
            self.conn,
            vehicleId=1,
            mechanicId=1,
            description="Duplicate service check",
        )
        addServiceToOrder(
            self.conn,
            orderId=orderId,
            serviceId=1,
            hoursWorked=1.0,
            finalPrice=280.00,
        )

        linesBefore = self.conn.execute(
            """
            SELECT order_id, service_id, hours_worked, final_price
            FROM order_services
            WHERE order_id = ?
            """,
            (orderId,),
        ).fetchall()

        with self.assertRaises(ValueError):
            addServiceToOrder(
                self.conn,
                orderId=orderId,
                serviceId=1,
                hoursWorked=2.0,
                finalPrice=300.00,
            )

        linesAfter = self.conn.execute(
            """
            SELECT order_id, service_id, hours_worked, final_price
            FROM order_services
            WHERE order_id = ?
            """,
            (orderId,),
        ).fetchall()
        statusAfter = self.conn.execute(
            "SELECT status FROM service_orders WHERE id = ?",
            (orderId,),
        ).fetchone()[0]

        self.assertEqual(linesAfter, linesBefore)
        self.assertEqual(statusAfter, "in_progress")


if __name__ == "__main__":
    unittest.main()