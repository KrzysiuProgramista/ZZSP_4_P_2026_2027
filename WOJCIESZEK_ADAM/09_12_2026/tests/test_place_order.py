from domain.entities import Customer, Order, OrderItem
from domain.events import EventBus, OrderPlaced
from application.use_cases import PlaceOrderUseCase


class FakeRepo:
    def get_customer(self, customer_id):
        return Customer(customer_id, "user@example.com")

    def save_order(self, order):
        pass


class DummyPayment:
    def process(self, order):
        pass


def test_place_order_publishes_event():
    bus = EventBus()
    published = []
    bus.subscribe(published.append)

    use_case = PlaceOrderUseCase(FakeRepo(), DummyPayment(), bus)
    order = Order("ORD-1", "cust_123", [OrderItem("p1", 1)])
    use_case.execute(order)

    assert published == [OrderPlaced("ORD-1", "user@example.com")]
