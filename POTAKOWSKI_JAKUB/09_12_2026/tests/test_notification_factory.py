import pytest

from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.sms_sender import SmsSender
from infrastructure.notifications.notification_factory import NotificationSenderFactory


def test_factory_creates_email_sender():
    sender = NotificationSenderFactory.create("email")
    assert isinstance(sender, EmailSender)


def test_factory_creates_sms_sender():
    sender = NotificationSenderFactory.create("sms")
    assert isinstance(sender, SmsSender)


def test_factory_ignores_channel_case_and_whitespace():
    sender = NotificationSenderFactory.create("  EMAIL  ")
    assert isinstance(sender, EmailSender)


def test_factory_rejects_unknown_channel():
    with pytest.raises(ValueError, match="Unsupported notification channel"):
        NotificationSenderFactory.create("push")
