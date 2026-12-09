import uuid
from domain.entities import Order, OrderItem
from domain.events import OrderConfirmed
from domain.interfaces import IEventBus, IOrderRepository


class PlaceOrderUseCase:
    def __init__(self, order_repo: IOrderRepository, event_bus: IEventBus) -> None:
        self.order_repo = order_repo
        self.event_bus = event_bus

    def execute(self, customer_id: str, items: list[dict]) -> str:
        # Validate stock for each item
        for item in items:
            if not self.order_repo.check_stock(item["product_id"], item["quantity"]):
                raise ValueError("Insufficient stock")

        # Create order with proper entities
        order_id = str(uuid.uuid4())
        order_items = [OrderItem(item["product_id"], item["quantity"]) for item in items]
        order = Order(order_id, customer_id, order_items)
        self.order_repo.save_order(order)

        # Publish domain event for independent reactions
        customer = self.order_repo.get_customer(customer_id)
        self.event_bus.publish(
            OrderConfirmed(
                order_id=order_id,
                customer_id=customer.id,
                customer_email=customer.email,
            )
        )

        return order_id