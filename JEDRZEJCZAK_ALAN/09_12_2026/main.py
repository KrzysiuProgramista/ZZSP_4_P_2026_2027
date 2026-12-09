import argparse
from functools import partial
from pathlib import Path

from application.notifications import SendOrderConfirmation
from application.order_events import OrderPlacedEvents
from application.use_cases import PlaceOrderUseCase
from infrastructure.audit import append_order_audit
from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.sms_sender import SmsSender
from infrastructure.repositories.sqlite_repo import SqliteOrderRepository


def main() -> None:
    parser = argparse.ArgumentParser(description="Place a demo order in ShopFlow.")
    parser.add_argument("--channel", choices=("sms", "email"), default="sms")
    parser.add_argument("--audit", action="store_true", help="Append the event to order_audit.jsonl.")
    args = parser.parse_args()

    repo = SqliteOrderRepository()
    sender = SmsSender() if args.channel == "sms" else EmailSender()
    events = OrderPlacedEvents()
    events.subscribe(SendOrderConfirmation(repo, sender))
    if args.audit:
        events.subscribe(partial(append_order_audit, path=Path("order_audit.jsonl")))

    use_case = PlaceOrderUseCase(repo, events)
    try:
        order_id = use_case.execute("cust_123", [{"product_id": "p1", "quantity": 1}])
        print(f"Order placed successfully: {order_id}")
    except Exception as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
