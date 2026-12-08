from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from apps.admin_ops.services import log_activity
from apps.resumes.models import Resume
from apps.study.models import BookmarkedQuestion, QuestionReport, UserQuestionProgress
from apps.subscriptions.services import (
    enforce_bookmark_quota,
    enforce_daily_practice_quota,
    enforce_question_generation_quota,
)
from apps.taxonomy.models import CareerField, ExperienceLevel, Industry, JobRole, Language
from .models import Question, QuestionCategory, QuestionGenerationRequest
from .serializers import (
    QuestionDetailSerializer,
    QuestionGenerateInputSerializer,
    QuestionGenerationRequestSerializer,
    QuestionListSerializer,
)
from .tasks import generate_questions_task


class QuestionGenerateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_gen"

    def post(self, request):
        serializer = QuestionGenerateInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        enforce_question_generation_quota(request.user, data["requested_count"])

        industry = Industry.objects.filter(id=data["industry"], is_active=True).first()
        career_field = CareerField.objects.filter(id=data["career_field"], industry=industry, is_active=True).first()
        job_role = JobRole.objects.filter(id=data["job_role"], career_field=career_field, is_active=True).first()
        exp_level = ExperienceLevel.objects.filter(id=data["experience_level"], is_active=True).first()
        language = Language.objects.filter(id=data["language"], is_active=True).first()
        category = QuestionCategory.objects.filter(id=data["category"], is_active=True).first()

        if not all([industry, career_field, job_role, exp_level, language, category]):
            return Response(
                {"error": {"code": "INVALID_TAXONOMY", "message": "Invalid industry, role, language, or category selection.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        resume = None
        if data["use_resume"]:
            resume = Resume.objects.filter(user=request.user, is_active=True).first()

        gen_req = QuestionGenerationRequest.objects.create(
            user=request.user,
            industry=industry,
            career_field=career_field,
            job_role=job_role,
            experience_level=exp_level,
            language=language,
            category=category,
            difficulty=data["difficulty"],
            resume=resume,
            requested_count=data["requested_count"],
            status="PENDING",
        )
        task = generate_questions_task.delay(str(gen_req.id))
        gen_req.celery_task_id = str(getattr(task, "id", ""))
        gen_req.save(update_fields=["celery_task_id"])
        gen_req.refresh_from_db()

        return Response(QuestionGenerationRequestSerializer(gen_req).data, status=status.HTTP_202_ACCEPTED)


class QuestionGenerationStatusView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = QuestionGenerationRequestSerializer
    lookup_field = "id"

    def get_queryset(self):
        return QuestionGenerationRequest.objects.filter(user=self.request.user).select_related(
            "job_role", "language", "category"
        )


class QuestionGenerationListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = QuestionGenerationRequestSerializer

    def get_queryset(self):
        return QuestionGenerationRequest.objects.filter(user=self.request.user).select_related(
            "job_role", "language", "category"
        )


class QuestionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = QuestionListSerializer
    search_fields = ["title", "technology", "topic", "company_tag", "answer__detailed_answer", "related_skills_json"]
    ordering_fields = ["created_at", "difficulty"]

    def get_queryset(self):
        qs = (
            Question.objects.filter(review_status="APPROVED")
            .filter(Q(owner_user__isnull=True) | Q(owner_user=self.request.user))
            .select_related("industry", "career_field", "job_role", "experience_level", "category", "language")
        )
        params = self.request.query_params
        if params.get("industry"):
            qs = qs.filter(industry_id=params["industry"])
        if params.get("career_field"):
            qs = qs.filter(career_field_id=params["career_field"])
        if params.get("job_role"):
            qs = qs.filter(job_role_id=params["job_role"])
        if params.get("difficulty"):
            qs = qs.filter(difficulty=params["difficulty"])
        elif params.get("beginner_default") == "true":
            prof = getattr(self.request.user, "profile", None)
            if not prof or not prof.experience_level or prof.experience_level.code in ("STUDENT", "FRESHER", "ENTRY"):
                qs = qs.filter(difficulty="EASY")
        if params.get("category"):
            qs = qs.filter(category_id=params["category"])
        if params.get("technology"):
            qs = qs.filter(technology__icontains=params["technology"])
        if params.get("topic"):
            qs = qs.filter(topic__icontains=params["topic"])
        if params.get("company_tag"):
            qs = qs.filter(company_tag__icontains=params["company_tag"])
        if params.get("generation_request"):
            qs = qs.filter(generation_request_id=params["generation_request"])
        if params.get("mine") == "true":
            qs = qs.filter(Q(owner_user=self.request.user) | Q(generation_request__user=self.request.user))
        if params.get("is_read") == "true":
            qs = qs.filter(user_progress__user=self.request.user, user_progress__is_read=True)
        elif params.get("is_read") == "false":
            read_ids = UserQuestionProgress.objects.filter(user=self.request.user, is_read=True).values_list("question_id", flat=True)
            qs = qs.exclude(id__in=read_ids)
        if params.get("bookmarked") == "true":
            qs = qs.filter(bookmarked_by__user=self.request.user)
        return qs.distinct()

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        progress_qs = UserQuestionProgress.objects.filter(user=self.request.user)
        ctx["progress_map"] = {p.question_id: p for p in progress_qs}
        ctx["bookmark_ids"] = set(
            BookmarkedQuestion.objects.filter(user=self.request.user).values_list("question_id", flat=True)
        )
        return ctx


class QuestionDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = QuestionDetailSerializer
    lookup_field = "id"

    def get_queryset(self):
        return Question.objects.filter(
            Q(owner_user__isnull=True) | Q(owner_user=self.request.user)
        ).select_related("industry", "career_field", "job_role", "experience_level", "category", "language", "answer")

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["progress_map"] = {p.question_id: p for p in UserQuestionProgress.objects.filter(user=self.request.user)}
        ctx["bookmark_ids"] = set(
            BookmarkedQuestion.objects.filter(user=self.request.user).values_list("question_id", flat=True)
        )
        return ctx


class QuestionMarkReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        question = Question.objects.filter(Q(owner_user__isnull=True) | Q(owner_user=request.user), id=id).first()
        if not question:
            return Response({"error": {"code": "NOT_FOUND", "message": "Question not found.", "details": {}}}, status=404)

        enforce_daily_practice_quota(request.user)

        now = timezone.now()
        time_spent = int(request.data.get("time_spent_seconds", 0) or 0)
        prog, created = UserQuestionProgress.objects.get_or_create(
            user=request.user,
            question=question,
            defaults={"is_read": True, "read_count": 1, "first_read_at": now, "last_read_at": now, "time_spent_seconds": time_spent},
        )
        if not created:
            prog.is_read = True
            prog.read_count += 1
            if not prog.first_read_at:
                prog.first_read_at = now
            prog.last_read_at = now
            prog.time_spent_seconds += max(time_spent, 0)
            prog.save()

        log_activity(user=request.user, event_type="QUESTION_READ", entity_type="Question", entity_id=str(question.id))
        return Response({"is_read": True, "read_count": prog.read_count, "last_read_at": prog.last_read_at})


class QuestionMarkUnreadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        prog = UserQuestionProgress.objects.filter(user=request.user, question_id=id).first()
        if prog:
            prog.is_read = False
            prog.save(update_fields=["is_read", "updated_at"])
        return Response({"is_read": False})


class QuestionBookmarkToggleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        question = Question.objects.filter(Q(owner_user__isnull=True) | Q(owner_user=request.user), id=id).first()
        if not question:
            return Response({"error": {"code": "NOT_FOUND", "message": "Question not found.", "details": {}}}, status=404)

        note = request.data.get("note", "")
        needs_revision = request.data.get("needs_revision")
        existing = BookmarkedQuestion.objects.filter(user=request.user, question=question).first()
        if existing and "note" not in request.data and needs_revision is None:
            existing.delete()
            bookmarked = False
        elif existing:
            existing.note = note
            existing.save(update_fields=["note"])
            bookmarked = True
        else:
            enforce_bookmark_quota(request.user)
            BookmarkedQuestion.objects.create(user=request.user, question=question, note=note)
            bookmarked = True

        if needs_revision is not None:
            prog, _ = UserQuestionProgress.objects.get_or_create(user=request.user, question=question)
            prog.needs_revision = bool(needs_revision)
            prog.save(update_fields=["needs_revision", "updated_at"])

        return Response({"is_bookmarked": bookmarked})


class QuestionReportView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        question = Question.objects.filter(id=id).first()
        if not question:
            return Response({"error": {"code": "NOT_FOUND", "message": "Question not found.", "details": {}}}, status=404)
        reason = (request.data.get("reason") or "").strip()
        if len(reason) < 5:
            return Response({"error": {"code": "INVALID_REASON", "message": "Please describe the issue.", "details": {}}}, status=400)
        QuestionReport.objects.create(user=request.user, question=question, reason=reason)
        question.report_count += 1
        question.save(update_fields=["report_count"])
        return Response({"message": "Report submitted for administrator review."})
