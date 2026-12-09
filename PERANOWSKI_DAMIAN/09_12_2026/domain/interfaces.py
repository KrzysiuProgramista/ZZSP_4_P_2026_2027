from abc import ABC, abstractmethod
from typing import Callable, Protocol, TypeVar
from .entities import Customer, Order

TEvent = TypeVar("TEvent")


class IOrderRepository(ABC):
    @abstractmethod
    def check_stock(self, product_id: str, quantity: int) -> bool:
        pass

    @abstractmethod
    def save_order(self, order: Order) -> None:
        pass

    @abstractmethod
    def get_customer(self, customer_id: str) -> Customer:
        pass


class IPaymentProcessor(ABC):
    @abstractmethod
    def process(self, amount: float, details: dict) -> bool: ...


class IEventBus(Protocol):
    def subscribe(
        self, event_type: type[TEvent], handler: Callable[[TEvent], None]
    ) -> None: ...

    def publish(self, event: object) -> None: ...