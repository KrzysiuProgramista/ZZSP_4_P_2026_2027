from domain.entities import OrderPlacedEvent
from domain.interfaces import IOrderPlacedObserver

class EmailSender(IOrderPlacedObserver):
    def update(self, event: OrderPlacedEvent) -> None:
        # In production, integrate with SMTP or a service like SendGrid.
        print(f"[EMAIL] Sent to {event.customer_email}: Order {event.order_id} confirmed!")
