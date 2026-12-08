from rest_framework import serializers
from .models import AnswerEvaluation, MockTest, MockTestQuestion, TestAttempt, TestResult, UserTestAnswer


class MockTestCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=180)
    test_type = serializers.ChoiceField(choices=["MCQ", "WRITTEN"])
    industry = serializers.UUIDField()
    job_role = serializers.UUIDField()
    language = serializers.IntegerField()
    difficulty = serializers.ChoiceField(choices=["EASY", "MEDIUM", "HARD", "EXPERT", "MIXED"])
    categories = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    question_count = serializers.IntegerField(min_value=1, max_value=100)
    duration_minutes = serializers.IntegerField(min_value=5, max_value=180)
    is_resume_based = serializers.BooleanField(default=False)


class MockTestListSerializer(serializers.ModelSerializer):
    industry_name = serializers.CharField(source="industry.name", read_only=True)
    job_role_name = serializers.CharField(source="job_role.name", read_only=True)
    language_name = serializers.CharField(source="language.name", read_only=True)
    attempt_count = serializers.IntegerField(source="attempts.count", read_only=True)

    class Meta:
        model = MockTest
        fields = [
            "id",
            "title",
            "test_type",
            "industry_name",
            "job_role_name",
            "language_name",
            "difficulty",
            "question_count",
            "duration_minutes",
            "total_marks",
            "is_resume_based",
            "attempt_count",
            "created_at",
        ]


class AnswerEvaluationSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerEvaluation
        fields = [
            "id",
            "version",
            "accuracy_score",
            "technical_correctness_score",
            "completeness_score",
            "relevance_score",
            "clarity_score",
            "practical_understanding_score",
            "overall_score",
            "factual_vs_style_notes",
            "feedback",
            "suggested_improvements",
            "better_sample_answer",
            "ai_model_used",
            "evaluated_at",
        ]


class ActiveAttemptQuestionSerializer(serializers.ModelSerializer):
    question_id = serializers.UUIDField(source="question.id", read_only=True)
    title = serializers.CharField(source="question.title", read_only=True)
    question_explanation = serializers.SerializerMethodField()
    difficulty = serializers.CharField(source="question.difficulty", read_only=True)
    category_name = serializers.CharField(source="question.category.name", read_only=True)
    options = serializers.SerializerMethodField()

    class Meta:
        model = MockTestQuestion
        fields = [
            "id",
            "question_id",
            "order_index",
            "marks",
            "title",
            "question_explanation",
            "difficulty",
            "category_name",
            "options",
        ]

    def get_question_explanation(self, obj):
        ans = getattr(obj.question, "answer", None)
        if not ans:
            return ""
        lang_code = self.context.get("lang_code", "en")
        loc = ans.localized_content_json or {}
        block = loc.get(lang_code) or (loc.get("hi") if lang_code in ("hi", "hinglish") else {}) or loc.get("en") or {}
        return block.get("question_explanation") or ans.question_explanation or obj.question.title

    def get_options(self, obj):
        # Strip correctness flags during an active attempt
        return [{"key": o["key"], "text": o["text"]} for o in (obj.question.mcq_options_json or [])]


class TestResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestResult
        fields = [
            "id",
            "total_questions",
            "correct_count",
            "incorrect_count",
            "unanswered_count",
            "total_marks",
            "obtained_marks",
            "percentage",
            "avg_time_per_question_seconds",
            "topic_breakdown_json",
            "difficulty_breakdown_json",
            "strong_topics_json",
            "weak_topics_json",
            "correction_note",
            "calculated_at",
        ]


class TestAttemptSummarySerializer(serializers.ModelSerializer):
    mock_test_title = serializers.CharField(source="mock_test.title", read_only=True)
    test_type = serializers.CharField(source="mock_test.test_type", read_only=True)
    job_role_name = serializers.CharField(source="mock_test.job_role.name", read_only=True)
    result = TestResultSerializer(read_only=True)

    class Meta:
        model = TestAttempt
        fields = [
            "id",
            "mock_test",
            "mock_test_title",
            "test_type",
            "job_role_name",
            "attempt_number",
            "status",
            "started_at",
            "expires_at",
            "submitted_at",
            "time_taken_seconds",
            "is_auto_submitted",
            "result",
        ]
