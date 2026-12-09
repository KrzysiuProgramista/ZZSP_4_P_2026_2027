from application.use_cases import PlaceOrderUseCase
from domain.events import OrderConfirmed
from infrastructure.events.event_bus import EventBus
from infrastructure.notifications.handlers import (
    send_email_confirmation,
    send_sms_confirmation,
)
from infrastructure.repositories.sqlite_repo import SqliteOrderRepository

if __name__ == "__main__":
    # Wire dependencies at the boundary
    repo = SqliteOrderRepository()
    event_bus = EventBus()
    event_bus.subscribe(OrderConfirmed, send_email_confirmation)
    event_bus.subscribe(OrderConfirmed, send_sms_confirmation)

    use_case = PlaceOrderUseCase(repo, event_bus)

    try:
        order_id = use_case.execute("cust_123", [{"product_id": "p1", "quantity": 1}])
        print(f"Order placed successfully: {order_id}")
    except Exception as e:
        print(f"Error: {e}")