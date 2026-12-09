import uuid
from domain.entities import Order, OrderItem
from domain.events import EventBus
from application.use_cases import PlaceOrderUseCase
from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.sms_sender import SmsSender
from infrastructure.repositories.sqlite_repo import SqliteOrderRepository


class FakePayment:
    def process(self, order):
        print(f"[PAYMENT] Opłacono zamówienie {order.id}")


repo = SqliteOrderRepository()
payment = FakePayment()
email = EmailSender()
sms = SmsSender()

bus = EventBus()
bus.subscribe(lambda e: email.send_confirmation(e.email, e.order_id))
bus.subscribe(lambda e: sms.send_confirmation(e.email, e.order_id))

use_case = PlaceOrderUseCase(repo, payment, bus)

order = Order(
    id=f"ORD-{uuid.uuid4().hex[:6]}",
    customer_id="cust_123",
    items=[OrderItem(product_id="p1", quantity=1)],
)
use_case.execute(order)
