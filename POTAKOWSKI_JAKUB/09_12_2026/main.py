import os

from application.use_cases import PlaceOrderUseCase
from infrastructure.repositories.sqlite_repo import SqliteOrderRepository
from infrastructure.notifications.notification_factory import NotificationSenderFactory


if __name__ == "__main__":
    # Dependencies are configured at the application boundary.
    repo = SqliteOrderRepository()
    notification_channel = os.getenv("SHOPFLOW_NOTIFICATION_CHANNEL", "sms")
    notifier = NotificationSenderFactory.create(notification_channel)
    use_case = PlaceOrderUseCase(repo, notifier)

    try:
        order_id = use_case.execute(
            "cust_123",
            [{"product_id": "p1", "quantity": 1}],
        )
        print(f"Order placed successfully: {order_id}")
    except Exception as e:
        print(f"Error: {e}")
