from application.use_cases import PlaceOrderUseCase
from infrastructure.repositories.sqlite_repo import SqliteOrderRepository
from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.sms_sender import SmsSender
from infrastructure.events.order_event_publisher import OrderEventPublisher

if __name__ == "__main__":
    repo = SqliteOrderRepository()

    # Register any number of observers without changing the use case.
    publisher = OrderEventPublisher()
    publisher.subscribe(EmailSender())
    publisher.subscribe(SmsSender())

    use_case = PlaceOrderUseCase(repo, publisher)
    try:
        order_id = use_case.execute("cust_123", [{"product_id": "p1", "quantity": 1}])
        print(f"Order placed successfully: {order_id}")
    except (ValueError, KeyError) as error:
        print(f"Error: {error}")
