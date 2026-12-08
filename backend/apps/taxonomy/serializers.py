from rest_framework import serializers
from .models import CareerField, ExperienceLevel, Industry, JobRole, Language, Skill, UserSkill


class IndustrySerializer(serializers.ModelSerializer):
    field_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Industry
        fields = ["id", "name", "slug", "description", "icon", "display_order", "is_active", "field_count"]


class CareerFieldSerializer(serializers.ModelSerializer):
    industry_name = serializers.CharField(source="industry.name", read_only=True)

    class Meta:
        model = CareerField
        fields = ["id", "industry", "industry_name", "name", "slug", "description", "is_active"]


class JobRoleSerializer(serializers.ModelSerializer):
    career_field_name = serializers.CharField(source="career_field.name", read_only=True)
    industry_id = serializers.UUIDField(source="career_field.industry_id", read_only=True)

    class Meta:
        model = JobRole
        fields = [
            "id",
            "career_field",
            "career_field_name",
            "industry_id",
            "name",
            "slug",
            "description",
            "typical_skills",
            "is_active",
        ]


class ExperienceLevelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExperienceLevel
        fields = ["id", "code", "name", "min_years", "max_years", "display_order", "is_active"]


class LanguageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Language
        fields = ["id", "code", "name", "native_name", "is_active", "is_default"]


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "slug", "category"]


class UserSkillSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)
    skill_category = serializers.CharField(source="skill.category", read_only=True)

    class Meta:
        model = UserSkill
        fields = ["id", "skill", "skill_name", "skill_category", "proficiency", "source"]
