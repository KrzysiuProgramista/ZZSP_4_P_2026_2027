from dataclasses import dataclass


@dataclass(frozen=True)
class OrderConfirmed:
    order_id: str
    customer_id: str
    customer_email: str