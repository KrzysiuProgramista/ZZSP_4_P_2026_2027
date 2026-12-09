import uuid

from application.order_events import OrderPlaced, OrderPlacedEvents
from domain.entities import Order, OrderItem
from domain.interfaces import IOrderRepository


class PlaceOrderUseCase:
    def __init__(self, order_repo: IOrderRepository, events: OrderPlacedEvents):
        self.order_repo = order_repo
        self.events = events

    def execute(self, customer_id: str, items: list[dict]) -> str:
        for item in items:
            if not self.order_repo.check_stock(item["product_id"], item["quantity"]):
                raise ValueError("Insufficient stock")

        order_id = str(uuid.uuid4())
        order_items = [OrderItem(item["product_id"], item["quantity"]) for item in items]
        order = Order(order_id, customer_id, order_items)
        self.order_repo.save_order(order)
        self.events.publish(OrderPlaced(order_id, customer_id))
        return order_id
