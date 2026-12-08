from django.conf import settings
from django.core.mail import send_mail
from .models import Notification


def create_notification(
    user,
    title: str,
    message: str,
    category: str = "SYSTEM",
    action_url: str = "",
    send_email: bool = False,
) -> Notification:
    email_sent = False
    if send_email and getattr(user, "email", None):
        try:
            send_mail(
                subject=title,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            email_sent = True
        except Exception:
            email_sent = False

    return Notification.objects.create(
        user=user,
        category=category,
        title=title,
        message=message,
        action_url=action_url,
        email_sent=email_sent,
    )
