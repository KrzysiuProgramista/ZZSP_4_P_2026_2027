
from domain.interfaces import INotificationSender
from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.sms_sender import SmsSender


class NotificationSenderFactory:
    _SENDERS: dict[str, type[INotificationSender]] = {
        "email": EmailSender,
        "sms": SmsSender,
    }

    @classmethod
    def create(cls, channel: str) -> INotificationSender:
        normalized_channel = channel.strip().lower()

        sender_class = cls._SENDERS.get(normalized_channel)

        if sender_class is None:
            supported_channels = ", ".join(sorted(cls._SENDERS))
            raise ValueError(
                f"Unsupported notification channel '{channel}'. "
                f"Supported channels: {supported_channels}."
            )

        return sender_class()
