
import pytest

from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.factory import NotificationSenderFactory
from infrastructure.notifications.sms_sender import SmsSender


@pytest.mark.parametrize(
    ("channel", "expected_sender"),
    [
        ("email", EmailSender),
        ("sms", SmsSender),
        ("SMS", SmsSender),
    ],
)
def test_create_returns_correct_sender(channel, expected_sender):
    sender = NotificationSenderFactory.create(channel)

    assert isinstance(sender, expected_sender)


def test_create_raises_error_for_unsupported_channel():
    with pytest.raises(
        ValueError,
        match="Unsupported notification channel 'push'",
    ):
        NotificationSenderFactory.create("push")
