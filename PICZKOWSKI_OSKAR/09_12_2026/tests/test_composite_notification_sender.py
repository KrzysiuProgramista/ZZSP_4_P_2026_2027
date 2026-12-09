from unittest.mock import Mock

from infrastructure.notifications.composite_sender import CompositeNotificationSender


def test_composite_sends_confirmation_through_all_channels():
    email_sender = Mock()
    sms_sender = Mock()
    notifier = CompositeNotificationSender([email_sender, sms_sender])

    notifier.send_confirmation("customer@example.com", "order-123")

    email_sender.send_confirmation.assert_called_once_with(
        "customer@example.com", "order-123"
    )
    sms_sender.send_confirmation.assert_called_once_with(
        "customer@example.com", "order-123"
    )


def test_composite_with_no_senders_does_not_fail():
    notifier = CompositeNotificationSender([])

    notifier.send_confirmation("customer@example.com", "order-123")
