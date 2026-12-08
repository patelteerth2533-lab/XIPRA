from django.conf import settings
from django.db import models
from apps.core.models import UUIDTimeStampedModel


class Notification(UUIDTimeStampedModel):
    CATEGORY_CHOICES = [
        ("AUTH", "Account & Security"),
        ("TEST_RESULT", "Mock Test Result"),
        ("SUBSCRIPTION", "Subscription"),
        ("SYSTEM", "Platform Announcement"),
        ("REMINDER", "Preparation Reminder"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    category = models.CharField(max_length=25, choices=CATEGORY_CHOICES, default="SYSTEM")
    title = models.CharField(max_length=200)
    message = models.TextField()
    action_url = models.CharField(max_length=255, blank=True, default="")
    is_read = models.BooleanField(default=False, db_index=True)
    email_sent = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "is_read", "-created_at"])]

    def __str__(self):
        return f"{self.user_id}: {self.title}"
