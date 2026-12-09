from domain.entities import OrderPlacedEvent
from domain.interfaces import IOrderPlacedObserver

class SmsSender(IOrderPlacedObserver):
    def update(self, event: OrderPlacedEvent) -> None:
        # In production, integrate with an SMS provider.
        print(f"[SMS] Sent confirmation for order {event.order_id}")
