## Refactor: Decouple Order Notifications with the Observer Pattern

This refactor replaces the single `INotificationSender` dependency with an **Observer** implementation (`EventBus` + typed `OrderConfirmed` event) and plain subscriber functions, removing unnecessary boilerplate layers.

### Design Audit

#### What varies?
Which downstream actions react when an order is confirmed (Email, SMS, both, or future audit/analytics).

#### Previous design
`PlaceOrderUseCase` accepted a single `INotificationSender` and called `send_confirmation(customer.email, order_id)`. Switching channels required commenting/uncommenting `EmailSender()` vs `SmsSender()` in `main.py`.

#### Why that wasn't enough
- **Tight coupling:** `PlaceOrderUseCase` could only trigger one notification channel. Adding a second reaction (e.g., sending both Email and SMS, or adding an audit log) required modifying the use case or introducing wrapper boilerplate.
- **Leaky contract:** `INotificationSender.send_confirmation(email, order_id)` forced `SmsSender` to accept an unused `email` parameter.
- **Unnecessary layers:** `email_sender.py` and `sms_sender.py` were stateless 4-line classes wrapping `print()`. Plain functions are simpler and easier to follow until a handler needs state or external SDK configuration.

### Trade-offs & Cost for the Next Reader
- **Benefit:** `PlaceOrderUseCase` stays focused on order creation and emits a typed `OrderConfirmed` event. Multiple independent handlers can be subscribed in `main.py` without touching the use case.
- **Cost:** Reading `PlaceOrderUseCase.execute()` no longer shows all side effects inline, you must check `main.py` to see active subscribers, and handler failure/retry policies would need to be added explicitly if required later.