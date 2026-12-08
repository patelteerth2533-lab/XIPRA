from django.contrib import admin
from .models import Payment, SubscriptionPlan, UserSubscription


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "price_monthly",
        "daily_practice_limit",
        "daily_ai_question_limit",
        "monthly_mock_test_limit",
        "monthly_resume_analysis_limit",
        "is_active",
    )
    list_filter = ("is_active",)


@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "status", "starts_at", "ends_at")
    list_filter = ("status", "plan")
    search_fields = ("user__email",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "currency", "provider", "status", "created_at")
    list_filter = ("status", "provider")
    search_fields = ("user__email", "provider_transaction_id")
