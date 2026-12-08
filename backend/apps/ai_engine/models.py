from django.conf import settings
from django.db import models


class AIUsageLog(models.Model):
    FEATURE_CHOICES = [
        ("QUESTION_GEN", "Question Generation"),
        ("RESUME_ANALYSIS", "Resume Analysis"),
        ("ANSWER_EVALUATION", "Written Answer Evaluation"),
        ("RECOMMENDATIONS", "Learning Recommendations"),
        ("MOCK_INTERVIEW", "AI Mock Interview"),
    ]
    STATUS_CHOICES = [
        ("SUCCESS", "Success"),
        ("RATE_LIMITED", "Rate Limited"),
        ("FAILED", "Failed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_usage_logs",
    )
    feature = models.CharField(max_length=30, choices=FEATURE_CHOICES, db_index=True)
    provider = models.CharField(max_length=50, default="openai")
    model_name = models.CharField(max_length=100, default="gpt-4o-mini")
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    estimated_cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    latency_ms = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="SUCCESS", db_index=True)
    error_detail = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class AIPromptTemplate(models.Model):
    key = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    feature = models.CharField(max_length=30, choices=AIUsageLog.FEATURE_CHOICES, default="QUESTION_GEN")
    system_prompt = models.TextField()
    user_prompt_template = models.TextField(blank=True, default="")
    model_name = models.CharField(max_length=100, default="gpt-4o-mini")
    temperature = models.FloatField(default=0.3)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["key"]

    def __str__(self):
        return f"{self.name} ({self.key})"


class AISettingsConfig(models.Model):
    provider = models.CharField(max_length=50, default="openai")
    default_model = models.CharField(max_length=100, default="gpt-4o-mini")
    advanced_model = models.CharField(max_length=100, default="gpt-4o")
    max_retries = models.PositiveIntegerField(default=3)
    timeout_seconds = models.PositiveIntegerField(default=60)
    daily_cost_cap_usd = models.DecimalField(max_digits=10, decimal_places=2, default=50)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI Settings Configuration"
        verbose_name_plural = "AI Settings Configurations"

    def __str__(self):
        return f"{self.provider} ({self.default_model})"
