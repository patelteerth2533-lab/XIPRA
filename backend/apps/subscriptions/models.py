from django.conf import settings
from django.db import models
from apps.core.models import UUIDTimeStampedModel


class SubscriptionPlan(UUIDTimeStampedModel):
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price_monthly = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    price_yearly = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="USD")
    daily_practice_limit = models.PositiveIntegerField(default=300)
    daily_ai_question_limit = models.PositiveIntegerField(default=50)
    monthly_ai_question_limit = models.PositiveIntegerField(default=1500)
    max_questions_per_request = models.PositiveIntegerField(default=50)
    monthly_mock_test_limit = models.PositiveIntegerField(default=30)
    monthly_resume_analysis_limit = models.PositiveIntegerField(default=10)
    monthly_ai_interview_limit = models.PositiveIntegerField(default=10)
    max_saved_questions = models.PositiveIntegerField(default=500)
    max_bookmarks = models.PositiveIntegerField(default=500)
    max_learning_roadmaps = models.IntegerField(default=10)
    allow_advanced_resume_analysis = models.BooleanField(default=False)
    allow_written_ai_evaluation = models.BooleanField(default=True)
    allow_advanced_analytics = models.BooleanField(default=False)
    allow_ai_interview_simulation = models.BooleanField(default=False)
    priority_ai_processing = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["price_monthly", "name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class UserSubscription(UUIDTimeStampedModel):
    STATUS_ACTIVE = "ACTIVE"
    STATUS_EXPIRED = "EXPIRED"
    STATUS_CANCELLED = "CANCELLED"
    STATUS_TRIAL = "TRIAL"

    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_EXPIRED, "Expired"),
        (STATUS_CANCELLED, "Cancelled"),
        (STATUS_TRIAL, "Trial"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT, related_name="user_subscriptions")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE, db_index=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(null=True, blank=True)
    auto_renew = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} -> {self.plan.code} ({self.status})"


class Payment(UUIDTimeStampedModel):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("SUCCEEDED", "Succeeded"),
        ("FAILED", "Failed"),
        ("REFUNDED", "Refunded"),
    ]
    PROVIDER_CHOICES = [
        ("STRIPE", "Stripe"),
        ("RAZORPAY", "Razorpay"),
        ("MANUAL_ADMIN", "Manual / Admin"),
        ("DEMO_CHECKOUT", "Configured Gateway Placeholder"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payments")
    subscription = models.ForeignKey(UserSubscription, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    provider = models.CharField(max_length=30, choices=PROVIDER_CHOICES, default="DEMO_CHECKOUT")
    provider_transaction_id = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    metadata_json = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
