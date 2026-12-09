import pytest

from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.factory import NotificationSenderFactory
from infrastructure.notifications.sms_sender import SmsSender


@pytest.mark.parametrize(
    ("channel", "sender_type"),
    [("email", EmailSender), ("sms", SmsSender), ("SMS", SmsSender)],
)
def test_factory_creates_sender_for_channel(channel, sender_type):
    assert isinstance(NotificationSenderFactory.create(channel), sender_type)


def test_factory_rejects_unsupported_channel():
    with pytest.raises(ValueError, match="Unsupported notification channel 'push'"):
        NotificationSenderFactory.create("push")