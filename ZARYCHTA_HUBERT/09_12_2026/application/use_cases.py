import uuid
from domain.entities import Order, OrderItem, OrderPlacedEvent
from domain.interfaces import IOrderRepository, IOrderEventPublisher

class PlaceOrderUseCase:
    def __init__(self, order_repo: IOrderRepository, event_publisher: IOrderEventPublisher):
        self.order_repo = order_repo
        self.event_publisher = event_publisher

    def execute(self, customer_id: str, items: list[dict]) -> str:
        if not items:
            raise ValueError("An order must contain at least one item")

        for item in items:
            if item["quantity"] <= 0:
                raise ValueError("Item quantity must be greater than zero")
            if not self.order_repo.check_stock(item["product_id"], item["quantity"]):
                raise ValueError("Insufficient stock")

        order_id = str(uuid.uuid4())
        order_items = [OrderItem(item["product_id"], item["quantity"]) for item in items]
        order = Order(order_id, customer_id, order_items)
        self.order_repo.save_order(order)

        customer = self.order_repo.get_customer(customer_id)
        event = OrderPlacedEvent(order_id, customer_id, customer.email)
        self.event_publisher.publish(event)
        return order_id
