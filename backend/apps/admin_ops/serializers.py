from rest_framework import serializers
from apps.accounts.models import User
from apps.ai_engine.models import AIPromptTemplate, AISettingsConfig, AIUsageLog
from apps.questions.models import Question, QuestionAnswer
from .models import ActivityLog, SystemSetting


class AdminUserListSerializer(serializers.ModelSerializer):
    role_code = serializers.SerializerMethodField()
    plan_name = serializers.SerializerMethodField()
    industry_name = serializers.SerializerMethodField()
    job_role_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "phone_number",
            "role_code",
            "account_status",
            "is_email_verified",
            "plan_name",
            "industry_name",
            "job_role_name",
            "last_login",
            "created_at",
        ]

    def get_role_code(self, obj):
        if obj.is_superuser:
            return "SUPER_ADMIN"
        return obj.role.code if obj.role else "NORMAL_USER"

    def get_plan_name(self, obj):
        sub = obj.subscriptions.filter(status="ACTIVE").select_related("plan").first()
        return sub.plan.name if sub else "Free Plan"

    def get_industry_name(self, obj):
        prof = getattr(obj, "profile", None)
        return prof.industry.name if prof and prof.industry else None

    def get_job_role_name(self, obj):
        prof = getattr(obj, "profile", None)
        return prof.job_role.name if prof and prof.job_role else None


class AdminQuestionWriteSerializer(serializers.ModelSerializer):
    question_explanation = serializers.CharField(write_only=True, required=False, default="")
    simple_answer = serializers.CharField(write_only=True, required=False, default="")
    interview_answer_en = serializers.CharField(write_only=True, required=False, default="")
    detailed_answer = serializers.CharField(write_only=True, required=False, default="")
    simple_explanation = serializers.CharField(write_only=True, required=False, default="")
    technical_explanation = serializers.CharField(write_only=True, required=False, default="")
    real_world_example = serializers.CharField(write_only=True, required=False, default="")
    practical_example = serializers.CharField(write_only=True, required=False, default="")
    code_example = serializers.CharField(write_only=True, required=False, allow_null=True, allow_blank=True, default=None)
    common_mistakes = serializers.CharField(write_only=True, required=False, default="")
    interview_tips = serializers.CharField(write_only=True, required=False, default="")
    important_points = serializers.ListField(write_only=True, required=False, default=list)
    related_topics = serializers.ListField(write_only=True, required=False, default=list)
    localized_content_json = serializers.JSONField(write_only=True, required=False, default=dict)

    class Meta:
        model = Question
        fields = [
            "id",
            "industry",
            "career_field",
            "job_role",
            "experience_level",
            "category",
            "language",
            "difficulty",
            "title",
            "technology",
            "topic",
            "company_tag",
            "question_type",
            "mcq_options_json",
            "related_skills_json",
            "review_status",
            "question_explanation",
            "simple_answer",
            "interview_answer_en",
            "detailed_answer",
            "simple_explanation",
            "technical_explanation",
            "real_world_example",
            "practical_example",
            "code_example",
            "common_mistakes",
            "interview_tips",
            "important_points",
            "related_topics",
            "localized_content_json",
        ]

    def create(self, validated_data):
        interview_en = validated_data.pop("interview_answer_en", "")
        detailed = validated_data.pop("detailed_answer", "") or interview_en
        simple_ans = validated_data.pop("simple_answer", "")
        answer_fields = {
            "question_explanation": validated_data.pop("question_explanation", ""),
            "simple_answer": simple_ans,
            "interview_answer_en": interview_en or detailed,
            "detailed_answer": detailed,
            "simple_explanation": validated_data.pop("simple_explanation", "") or simple_ans,
            "technical_explanation": validated_data.pop("technical_explanation", ""),
            "real_world_example": validated_data.pop("real_world_example", ""),
            "practical_example": validated_data.pop("practical_example", ""),
            "code_example": validated_data.pop("code_example", None),
            "common_mistakes": validated_data.pop("common_mistakes", ""),
            "interview_tips": validated_data.pop("interview_tips", ""),
            "important_points": validated_data.pop("important_points", []),
            "related_topics": validated_data.pop("related_topics", []),
            "localized_content_json": validated_data.pop("localized_content_json", {}),
        }
        validated_data["source_type"] = "ADMIN_CURATED"
        q = Question.objects.create(**validated_data)
        QuestionAnswer.objects.create(question=q, **answer_fields)
        return q


class ActivityLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True, default=None)
    actor_email = serializers.CharField(source="actor.email", read_only=True, default=None)

    class Meta:
        model = ActivityLog
        fields = ["id", "user_email", "actor_email", "event_type", "entity_type", "entity_id", "ip_address", "metadata_json", "created_at"]


class AIUsageLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True, default=None)

    class Meta:
        model = AIUsageLog
        fields = [
            "id",
            "user_email",
            "feature",
            "provider",
            "model_name",
            "prompt_tokens",
            "completion_tokens",
            "total_tokens",
            "estimated_cost_usd",
            "latency_ms",
            "status",
            "error_detail",
            "created_at",
        ]


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = ["id", "key", "value_json", "description", "is_public", "updated_at"]


class AIPromptTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIPromptTemplate
        fields = ["id", "key", "name", "feature", "system_prompt", "user_prompt_template", "model_name", "temperature", "is_active", "updated_at"]


class AISettingsConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = AISettingsConfig
        fields = ["id", "provider", "default_model", "advanced_model", "max_retries", "timeout_seconds", "daily_cost_cap_usd", "is_active", "updated_at"]
