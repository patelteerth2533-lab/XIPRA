from rest_framework import serializers
from .models import Resume, ResumeAnalysis


class ResumeAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeAnalysis
        fields = [
            "id",
            "extracted_name",
            "education_json",
            "skills_json",
            "technical_skills_json",
            "work_experience_json",
            "projects_json",
            "certifications_json",
            "achievements_json",
            "keywords_json",
            "suggested_roles_json",
            "missing_skills_json",
            "improvement_suggestions_json",
            "ai_model_used",
            "analyzed_at",
            "status",
            "error_message",
        ]


class ResumeSerializer(serializers.ModelSerializer):
    analysis = ResumeAnalysisSerializer(read_only=True)

    class Meta:
        model = Resume
        fields = [
            "id",
            "original_filename",
            "file_type",
            "file_size_bytes",
            "is_active",
            "extraction_status",
            "created_at",
            "analysis",
        ]
