from application.order_events import OrderPlaced
from domain.interfaces import INotificationSender, IOrderRepository


class SendOrderConfirmation:
    def __init__(self, repo: IOrderRepository, sender: INotificationSender):
        self.repo = repo
        self.sender = sender

    def __call__(self, event: OrderPlaced) -> None:
        customer = self.repo.get_customer(event.customer_id)
        self.sender.send_confirmation(customer.email, event.order_id)
