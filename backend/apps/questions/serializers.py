from rest_framework import serializers
from .models import Question, QuestionAnswer, QuestionCategory, QuestionGenerationRequest


def resolve_request_language_code(context: dict) -> str:
    lang = context.get("lang_code")
    if lang:
        return lang.lower()
    request = context.get("request")
    if request:
        q_lang = request.query_params.get("lang")
        if q_lang:
            return q_lang.lower()
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            prof = getattr(user, "profile", None)
            if prof and prof.preferred_language:
                return prof.preferred_language.code.lower()
    return "en"


class QuestionCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionCategory
        fields = ["id", "code", "name", "description", "is_active"]


class QuestionAnswerSerializer(serializers.ModelSerializer):
    selected_language = serializers.SerializerMethodField()
    question_explanation = serializers.SerializerMethodField()
    simple_answer = serializers.SerializerMethodField()
    interview_answer_en = serializers.SerializerMethodField()
    real_world_example = serializers.SerializerMethodField()
    important_points = serializers.SerializerMethodField()

    class Meta:
        model = QuestionAnswer
        fields = [
            "selected_language",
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
        ]

    def _get_loc_block(self, obj) -> dict:
        lang_code = resolve_request_language_code(self.context)
        loc = obj.localized_content_json or {}
        if lang_code in loc:
            return loc[lang_code]
        if lang_code in ("hi", "hinglish") and ("hi" in loc or "hinglish" in loc):
            return loc.get("hi") or loc.get("hinglish") or {}
        return loc.get("en") or {}

    def get_selected_language(self, obj):
        return resolve_request_language_code(self.context)

    def get_question_explanation(self, obj):
        block = self._get_loc_block(obj)
        return block.get("question_explanation") or obj.question_explanation or obj.question.title

    def get_simple_answer(self, obj):
        block = self._get_loc_block(obj)
        return block.get("simple_answer") or obj.simple_answer or obj.simple_explanation or obj.detailed_answer

    def get_interview_answer_en(self, obj):
        return obj.interview_answer_en or obj.detailed_answer

    def get_real_world_example(self, obj):
        block = self._get_loc_block(obj)
        return block.get("real_life_example") or obj.real_world_example

    def get_important_points(self, obj):
        block = self._get_loc_block(obj)
        return block.get("important_points") or obj.important_points or []


class QuestionListSerializer(serializers.ModelSerializer):
    industry_name = serializers.CharField(source="industry.name", read_only=True)
    career_field_name = serializers.CharField(source="career_field.name", read_only=True)
    job_role_name = serializers.CharField(source="job_role.name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    language_name = serializers.CharField(source="language.name", read_only=True)
    experience_level_name = serializers.CharField(source="experience_level.name", read_only=True)
    is_read = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    needs_revision = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = [
            "id",
            "title",
            "industry",
            "industry_name",
            "career_field",
            "career_field_name",
            "job_role",
            "job_role_name",
            "experience_level",
            "experience_level_name",
            "category",
            "category_name",
            "language",
            "language_name",
            "difficulty",
            "technology",
            "topic",
            "company_tag",
            "question_type",
            "related_skills_json",
            "source_type",
            "review_status",
            "is_read",
            "is_bookmarked",
            "needs_revision",
            "created_at",
        ]

    def _get_progress(self, obj):
        progress_map = self.context.get("progress_map", {})
        return progress_map.get(obj.id)

    def get_is_read(self, obj):
        prog = self._get_progress(obj)
        return bool(prog and prog.is_read)

    def get_needs_revision(self, obj):
        prog = self._get_progress(obj)
        return bool(prog and prog.needs_revision)

    def get_is_bookmarked(self, obj):
        bookmark_ids = self.context.get("bookmark_ids", set())
        return obj.id in bookmark_ids


class QuestionDetailSerializer(QuestionListSerializer):
    answer = QuestionAnswerSerializer(read_only=True)
    related_questions = serializers.SerializerMethodField()

    class Meta(QuestionListSerializer.Meta):
        fields = QuestionListSerializer.Meta.fields + [
            "mcq_options_json",
            "ai_model_used",
            "report_count",
            "answer",
            "related_questions",
        ]

    def get_related_questions(self, obj):
        qs = (
            Question.objects.filter(job_role=obj.job_role, review_status="APPROVED")
            .exclude(id=obj.id)
            .values("id", "title", "difficulty")[:5]
        )
        return list(qs)


class QuestionGenerateInputSerializer(serializers.Serializer):
    industry = serializers.UUIDField()
    career_field = serializers.UUIDField()
    job_role = serializers.UUIDField()
    experience_level = serializers.IntegerField()
    language = serializers.IntegerField()
    category = serializers.IntegerField()
    difficulty = serializers.ChoiceField(choices=["EASY", "MEDIUM", "HARD", "EXPERT"])
    requested_count = serializers.IntegerField(min_value=1, max_value=200)
    use_resume = serializers.BooleanField(default=False)


class QuestionGenerationRequestSerializer(serializers.ModelSerializer):
    job_role_name = serializers.CharField(source="job_role.name", read_only=True)
    language_name = serializers.CharField(source="language.name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = QuestionGenerationRequest
        fields = [
            "id",
            "job_role_name",
            "language_name",
            "category_name",
            "difficulty",
            "requested_count",
            "generated_count",
            "status",
            "error_message",
            "created_at",
            "completed_at",
        ]
