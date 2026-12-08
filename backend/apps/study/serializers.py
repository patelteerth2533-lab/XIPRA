from rest_framework import serializers
from apps.questions.serializers import QuestionListSerializer
from .models import BookmarkedQuestion, PreparationSession, UserQuestionProgress


class PreparationSessionSerializer(serializers.ModelSerializer):
    industry_name = serializers.CharField(source="industry.name", read_only=True)
    job_role_name = serializers.CharField(source="job_role.name", read_only=True)
    language_name = serializers.CharField(source="language.name", read_only=True)

    class Meta:
        model = PreparationSession
        fields = [
            "id",
            "title",
            "industry_name",
            "job_role_name",
            "language_name",
            "total_questions",
            "created_at",
            "last_accessed_at",
        ]


class ReadingHistorySerializer(serializers.ModelSerializer):
    question_title = serializers.CharField(source="question.title", read_only=True)
    difficulty = serializers.CharField(source="question.difficulty", read_only=True)
    category_name = serializers.CharField(source="question.category.name", read_only=True)
    job_role_name = serializers.CharField(source="question.job_role.name", read_only=True)

    class Meta:
        model = UserQuestionProgress
        fields = [
            "id",
            "question_id",
            "question_title",
            "difficulty",
            "category_name",
            "job_role_name",
            "is_read",
            "read_count",
            "first_read_at",
            "last_read_at",
            "time_spent_seconds",
            "needs_revision",
        ]


class BookmarkedQuestionSerializer(serializers.ModelSerializer):
    question = QuestionListSerializer(read_only=True)

    class Meta:
        model = BookmarkedQuestion
        fields = ["id", "question", "note", "created_at"]
