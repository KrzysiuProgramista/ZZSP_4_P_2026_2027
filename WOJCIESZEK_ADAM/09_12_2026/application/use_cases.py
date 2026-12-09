from domain.events import OrderPlaced

class PlaceOrderUseCase:
    def __init__(self, repo, payment, bus):
        self.repo = repo
        self.payment = payment
        self.bus = bus

    def execute(self, order):
        customer = self.repo.get_customer(order.customer_id)
        self.payment.process(order)
        self.repo.save_order(order)

        self.bus.publish(OrderPlaced(order.id, customer.email))
