from unittest import TestCase
from unittest.mock import Mock

from application.notifications import SendOrderConfirmation
from application.order_events import OrderPlaced, OrderPlacedEvents
from application.use_cases import PlaceOrderUseCase
from domain.entities import Customer, Order, OrderItem
from domain.interfaces import INotificationSender, IOrderRepository


class PlaceOrderTests(TestCase):
    def setUp(self):
        self.repo = Mock(spec=IOrderRepository)
        self.repo.check_stock.return_value = True
        self.repo.get_customer.return_value = Customer("cust_123", "test@example.com")
        self.sender = Mock(spec=INotificationSender)
        self.events = OrderPlacedEvents()
        self.events.subscribe(SendOrderConfirmation(self.repo, self.sender))
        self.service = PlaceOrderUseCase(self.repo, self.events)
        self.items = [{"product_id": "p1", "quantity": 1}]

    def test_saves_order_before_confirmation_and_publishes_same_id(self):
        timeline = []
        self.repo.save_order.side_effect = lambda order: timeline.append(("save", order.id))
        self.sender.send_confirmation.side_effect = lambda email, oid: timeline.append(("confirm", oid))
        self.events.subscribe(lambda event: timeline.append(("audit", event.order_id)))

        order_id = self.service.execute("cust_123", self.items)

        self.assertTrue(order_id)
        self.repo.save_order.assert_called_once_with(Order(order_id, "cust_123", [OrderItem("p1", 1)]))
        self.repo.get_customer.assert_called_once_with("cust_123")
        self.sender.send_confirmation.assert_called_once_with("test@example.com", order_id)
        self.assertEqual(timeline, [("save", order_id), ("confirm", order_id), ("audit", order_id)])

    def test_insufficient_stock_does_not_save_or_notify(self):
        self.repo.check_stock.side_effect = [True, False]
        with self.assertRaisesRegex(ValueError, "Insufficient stock"):
            self.service.execute("cust_123", self.items + [{"product_id": "p2", "quantity": 2}])
        self.repo.save_order.assert_not_called()
        self.repo.get_customer.assert_not_called()
        self.sender.send_confirmation.assert_not_called()

    def test_failed_save_does_not_publish(self):
        listener = Mock()
        self.events.subscribe(listener)
        self.repo.save_order.side_effect = RuntimeError("save failed")
        with self.assertRaisesRegex(RuntimeError, "save failed"):
            self.service.execute("cust_123", self.items)
        listener.assert_not_called()
        self.sender.send_confirmation.assert_not_called()

    def test_no_contact_lookup_without_confirmation_subscriber(self):
        events = OrderPlacedEvents()
        listener = Mock()
        events.subscribe(listener)
        order_id = PlaceOrderUseCase(self.repo, events).execute("cust_123", self.items)
        listener.assert_called_once_with(OrderPlaced(order_id, "cust_123"))
        self.repo.get_customer.assert_not_called()
