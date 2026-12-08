from rest_framework import serializers
from .models import Payment, SubscriptionPlan, UserSubscription


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = [
            "id",
            "code",
            "name",
            "description",
            "price_monthly",
            "price_yearly",
            "currency",
            "daily_practice_limit",
            "daily_ai_question_limit",
            "monthly_ai_question_limit",
            "max_questions_per_request",
            "monthly_mock_test_limit",
            "monthly_resume_analysis_limit",
            "monthly_ai_interview_limit",
            "max_saved_questions",
            "max_bookmarks",
            "max_learning_roadmaps",
            "allow_advanced_resume_analysis",
            "allow_written_ai_evaluation",
            "allow_advanced_analytics",
            "allow_ai_interview_simulation",
            "priority_ai_processing",
            "is_active",
        ]


class PaymentSerializer(serializers.ModelSerializer):
    plan_name = serializers.CharField(source="subscription.plan.name", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "plan_name",
            "amount",
            "currency",
            "provider",
            "provider_transaction_id",
            "status",
            "metadata_json",
            "created_at",
        ]
