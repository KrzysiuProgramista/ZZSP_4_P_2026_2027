from unittest.mock import Mock
import pytest
from application.use_cases import PlaceOrderUseCase
from domain.entities import Customer, OrderPlacedEvent
from infrastructure.events.order_event_publisher import OrderEventPublisher


def test_place_order_publishes_event():
    repo = Mock()
    repo.check_stock.return_value = True
    repo.get_customer.return_value = Customer(id="cust_123", email="test@example.com")
    publisher = Mock()

    use_case = PlaceOrderUseCase(repo, publisher)
    order_id = use_case.execute("cust_123", [{"product_id": "p1", "quantity": 1}])

    assert order_id
    repo.save_order.assert_called_once()
    publisher.publish.assert_called_once_with(
        OrderPlacedEvent(order_id, "cust_123", "test@example.com")
    )


def test_order_event_publisher_notifies_all_observers():
    publisher = OrderEventPublisher()
    email_observer = Mock()
    sms_observer = Mock()
    event = OrderPlacedEvent("order-1", "cust_123", "test@example.com")
    publisher.subscribe(email_observer)
    publisher.subscribe(sms_observer)

    publisher.publish(event)

    email_observer.update.assert_called_once_with(event)
    sms_observer.update.assert_called_once_with(event)


def test_order_event_publisher_does_not_subscribe_same_observer_twice():
    publisher = OrderEventPublisher()
    observer = Mock()
    publisher.subscribe(observer)
    publisher.subscribe(observer)
    publisher.publish(OrderPlacedEvent("order-1", "cust_123", "test@example.com"))
    observer.update.assert_called_once()


def test_order_requires_at_least_one_item():
    repo = Mock()
    publisher = Mock()
    use_case = PlaceOrderUseCase(repo, publisher)

    with pytest.raises(ValueError, match="at least one item"):
        use_case.execute("cust_123", [])


def test_order_rejects_non_positive_quantity():
    repo = Mock()
    publisher = Mock()
    use_case = PlaceOrderUseCase(repo, publisher)

    with pytest.raises(ValueError, match="greater than zero"):
        use_case.execute("cust_123", [{"product_id": "p1", "quantity": 0}])
