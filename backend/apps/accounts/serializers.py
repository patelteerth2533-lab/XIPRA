from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from apps.taxonomy.models import CareerField, ExperienceLevel, Industry, JobRole, Language
from apps.taxonomy.serializers import UserSkillSerializer
from .models import User, UserProfile


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)
    phone_number = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    profile_picture = serializers.ImageField(required=False, allow_null=True)

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.all_objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        password = attrs["password"]
        user = authenticate(username=email, password=password)
        if not user:
            raise serializers.ValidationError("Invalid email or password.")
        if user.deleted_at is not None or user.account_status == User.STATUS_INACTIVE:
            raise serializers.ValidationError("This account has been deactivated.")
        if user.account_status == User.STATUS_SUSPENDED:
            raise serializers.ValidationError("This account is currently suspended.")
        attrs["user"] = user
        return attrs


class UserSummarySerializer(serializers.ModelSerializer):
    role_code = serializers.SerializerMethodField()
    role_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "phone_number",
            "role_code",
            "role_name",
            "account_status",
            "is_email_verified",
            "last_login",
            "created_at",
        ]

    def get_role_code(self, obj):
        if obj.is_superuser:
            return "SUPER_ADMIN"
        return obj.role.code if obj.role else "NORMAL_USER"

    def get_role_name(self, obj):
        if obj.is_superuser:
            return "Super Admin"
        return obj.role.name if obj.role else "Normal User"


class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)
    full_name = serializers.CharField(source="user.full_name", required=False)
    phone_number = serializers.CharField(source="user.phone_number", required=False, allow_blank=True)
    industry_name = serializers.CharField(source="industry.name", read_only=True)
    career_field_name = serializers.CharField(source="career_field.name", read_only=True)
    job_role_name = serializers.CharField(source="job_role.name", read_only=True)
    experience_level_name = serializers.CharField(source="experience_level.name", read_only=True)
    preferred_language_name = serializers.CharField(source="preferred_language.name", read_only=True)
    preferred_language_code = serializers.CharField(source="preferred_language.code", read_only=True)
    skills = serializers.SerializerMethodField()
    subscription = serializers.SerializerMethodField()
    learning_stats = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "user",
            "full_name",
            "phone_number",
            "profile_picture",
            "industry",
            "industry_name",
            "career_field",
            "career_field_name",
            "job_role",
            "job_role_name",
            "experience_level",
            "experience_level_name",
            "preferred_language",
            "preferred_language_name",
            "preferred_language_code",
            "location",
            "education",
            "college_university",
            "graduation_details",
            "experience_status",
            "programming_languages",
            "frameworks",
            "preferred_technologies",
            "notification_preferences",
            "career_goals",
            "bio",
            "skills",
            "subscription",
            "learning_stats",
            "updated_at",
        ]

    def get_skills(self, obj):
        return UserSkillSerializer(obj.user.user_skills.select_related("skill").all(), many=True).data

    def get_subscription(self, obj):
        from apps.subscriptions.services import get_user_subscription_summary
        return get_user_subscription_summary(obj.user)

    def get_learning_stats(self, obj):
        from apps.analytics.services import compute_user_learning_stats
        return compute_user_learning_stats(obj.user)

    def validate(self, attrs):
        industry = attrs.get("industry", getattr(self.instance, "industry", None))
        career_field = attrs.get("career_field", getattr(self.instance, "career_field", None))
        job_role = attrs.get("job_role", getattr(self.instance, "job_role", None))
        if career_field and industry and career_field.industry_id != industry.id:
            raise serializers.ValidationError({"career_field": "Career field does not belong to selected industry."})
        if job_role and career_field and job_role.career_field_id != career_field.id:
            raise serializers.ValidationError({"job_role": "Job role does not belong to selected career field."})
        return attrs

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        for attr, val in user_data.items():
            setattr(instance.user, attr, val)
        if user_data:
            instance.user.save()
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(attrs["new_password"])
        return attrs
