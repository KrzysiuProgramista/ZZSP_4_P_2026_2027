import os
import tempfile
import unittest

from application.use_cases import PlaceOrderUseCase
from domain.events import OrderConfirmed
from infrastructure.events.event_bus import EventBus
from infrastructure.repositories.sqlite_repo import SqliteOrderRepository


class TestPlaceOrder(unittest.TestCase):
    def test_event_bus_notifies_all_subscribers(self) -> None:
        bus = EventBus()
        received: list[OrderConfirmed] = []

        bus.subscribe(OrderConfirmed, received.append)
        bus.subscribe(OrderConfirmed, received.append)

        event = OrderConfirmed(
            order_id="ord_1",
            customer_id="cust_123",
            customer_email="user@example.com",
        )
        bus.publish(event)

        self.assertEqual(received, [event, event])

    def test_place_order_publishes_order_confirmed_event(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            repo = SqliteOrderRepository(db_path=db_path)
            bus = EventBus()
            events: list[OrderConfirmed] = []
            bus.subscribe(OrderConfirmed, events.append)

            use_case = PlaceOrderUseCase(repo, bus)
            order_id = use_case.execute(
                "cust_123", [{"product_id": "p1", "quantity": 1}]
            )

            self.assertEqual(len(events), 1)
            self.assertEqual(
                events[0],
                OrderConfirmed(
                    order_id=order_id,
                    customer_id="cust_123",
                    customer_email="user@example.com",
                ),
            )


if __name__ == "__main__":
    unittest.main()