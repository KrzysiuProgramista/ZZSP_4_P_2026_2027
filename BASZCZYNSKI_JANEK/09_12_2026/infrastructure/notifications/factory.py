from domain.interfaces import INotificationSender
from infrastructure.notifications.email_sender import EmailSender
from infrastructure.notifications.sms_sender import SmsSender


class NotificationSenderFactory:
    _senders = {
        "email": EmailSender,
        "sms": SmsSender,
    }

    @classmethod
    def create(cls, channel: str) -> INotificationSender:
        try:
            sender_type = cls._senders[channel.lower()]
        except KeyError as error:
            supported = ", ".join(sorted(cls._senders))
            raise ValueError(
                f"Unsupported notification channel '{channel}'. "
                f"Choose one of: {supported}."
            ) from error

        return sender_type()