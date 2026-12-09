from domain.entities import OrderPlacedEvent
from domain.interfaces import IOrderEventPublisher, IOrderPlacedObserver

class OrderEventPublisher(IOrderEventPublisher):
    """Maintains subscribers and broadcasts order-placed events."""
    def __init__(self):
        self._observers: list[IOrderPlacedObserver] = []

    def subscribe(self, observer: IOrderPlacedObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: IOrderPlacedObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(self, event: OrderPlacedEvent) -> None:
        for observer in tuple(self._observers):
            observer.update(event)
