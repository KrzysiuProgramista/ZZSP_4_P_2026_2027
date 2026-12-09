from abc import ABC, abstractmethod
from .entities import Order, Customer, OrderPlacedEvent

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

class IOrderPlacedObserver(ABC):
    """Observer notified whenever an order has been successfully placed."""
    @abstractmethod
    def update(self, event: OrderPlacedEvent) -> None:
        pass

class IOrderEventPublisher(ABC):
    @abstractmethod
    def subscribe(self, observer: IOrderPlacedObserver) -> None:
        pass

    @abstractmethod
    def publish(self, event: OrderPlacedEvent) -> None:
        pass

class IPaymentProcessor(ABC):
    @abstractmethod
    def process(self, amount: float, details: dict) -> bool: ...
