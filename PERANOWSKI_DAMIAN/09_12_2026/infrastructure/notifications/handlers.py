from domain.events import OrderConfirmed


def send_email_confirmation(event: OrderConfirmed) -> None:
    # In production, integrate with SMTP or a service like SendGrid
    print(f"[EMAIL] Sent to {event.customer_email}: Order {event.order_id} confirmed!")


def send_sms_confirmation(event: OrderConfirmed) -> None:
    print(f"[SMS] Sent confirmation for order {event.order_id}")