from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class OrderPlaced:
    order_id: str
    customer_id: str


OrderHandler = Callable[[OrderPlaced], None]


class OrderPlacedEvents:
    def __init__(self) -> None:
        self._handlers: list[OrderHandler] = []

    def subscribe(self, handler: OrderHandler) -> None:
        if handler not in self._handlers:
            self._handlers.append(handler)

    def unsubscribe(self, handler: OrderHandler) -> None:
        self._handlers.remove(handler)

    def publish(self, event: OrderPlaced) -> None:
        for handler in tuple(self._handlers):
            handler(event)
