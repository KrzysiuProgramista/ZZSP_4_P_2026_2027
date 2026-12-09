from domain.interfaces import INotificationSender
from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.sms_sender import SmsSender


class NotificationSenderFactory:
    """Creates notification sender implementations based on a channel name."""

    @staticmethod
    def create(channel: str) -> INotificationSender:
        senders = {
            "email": EmailSender,
            "sms": SmsSender,
        }

        normalized_channel = channel.strip().lower()
        sender_class = senders.get(normalized_channel)

        if sender_class is None:
            available = ", ".join(sorted(senders))
            raise ValueError(
                f"Unsupported notification channel: {channel}. "
                f"Available channels: {available}"
            )

        return sender_class()
