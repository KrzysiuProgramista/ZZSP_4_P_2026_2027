from collections.abc import Iterable

from domain.interfaces import INotificationSender


class CompositeNotificationSender(INotificationSender):
    """Send an order confirmation through multiple notification strategies.

    Each child sender is treated uniformly through the INotificationSender
    abstraction. This is an implementation of the Composite design pattern.
    """

    def __init__(self, senders: Iterable[INotificationSender]):
        self._senders = tuple(senders)

    def send_confirmation(self, email: str, order_id: str) -> None:
        for sender in self._senders:
            sender.send_confirmation(email, order_id)
