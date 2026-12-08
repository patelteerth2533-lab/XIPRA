from datetime import timedelta
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.core.permissions import IsOwnerOrAdmin
from apps.subscriptions.services import enforce_mock_test_quota
from apps.taxonomy.models import Industry, JobRole, Language
from .models import MockTest, MockTestQuestion, TestAttempt, UserTestAnswer
from .serializers import (
    ActiveAttemptQuestionSerializer,
    AnswerEvaluationSerializer,
    MockTestCreateSerializer,
    MockTestListSerializer,
    TestAttemptSummarySerializer,
    TestResultSerializer,
)
from .services import create_custom_mock_test, grade_mcq_attempt
from .tasks import evaluate_written_attempt_task


class MockTestListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tests = (
            MockTest.objects.filter(user=request.user)
            .select_related("industry", "job_role", "language")
            .prefetch_related("attempts")
        )
        return Response(MockTestListSerializer(tests, many=True).data)

    def post(self, request):
        serializer = MockTestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        enforce_mock_test_quota(request.user, data["test_type"])

        industry = Industry.objects.filter(id=data["industry"], is_active=True).first()
        job_role = JobRole.objects.filter(id=data["job_role"], is_active=True).first()
        language = Language.objects.filter(id=data["language"], is_active=True).first()
        if not all([industry, job_role, language]):
            return Response(
                {"error": {"code": "INVALID_TAXONOMY", "message": "Invalid industry, job role, or language.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data["industry"] = industry
        data["job_role"] = job_role
        data["language"] = language
        mock_test = create_custom_mock_test(request.user, data)
        return Response(MockTestListSerializer(mock_test).data, status=status.HTTP_201_CREATED)


class StartTestAttemptView(APIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def post(self, request, id):
        mock_test = MockTest.objects.filter(id=id).first()
        if not mock_test:
            return Response({"error": {"code": "NOT_FOUND", "message": "Mock test not found.", "details": {}}}, status=404)
        self.check_object_permissions(request, mock_test)

        attempt_num = mock_test.attempts.count() + 1
        attempt = TestAttempt.objects.create(
            mock_test=mock_test,
            user=request.user,
            attempt_number=attempt_num,
            status="IN_PROGRESS",
            expires_at=timezone.now() + timedelta(minutes=mock_test.duration_minutes),
        )
        return Response(TestAttemptSummarySerializer(attempt).data, status=status.HTTP_201_CREATED)


class AttemptListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = TestAttemptSummarySerializer

    def get_queryset(self):
        return (
            TestAttempt.objects.filter(user=self.request.user)
            .select_related("mock_test__job_role", "result")
            .order_by("-started_at")
        )


class AttemptDetailView(APIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get(self, request, attempt_id):
        attempt = TestAttempt.objects.select_related("mock_test__job_role", "mock_test__language").filter(id=attempt_id).first()
        if not attempt:
            return Response({"error": {"code": "NOT_FOUND", "message": "Test attempt not found.", "details": {}}}, status=404)
        self.check_object_permissions(request, attempt)

        questions = attempt.mock_test.test_questions.select_related("question__category", "question__answer").order_by("order_index")
        prof = getattr(request.user, "profile", None)
        lang_code = (
            request.query_params.get("lang")
            or (prof.preferred_language.code if prof and prof.preferred_language else None)
            or attempt.mock_test.language.code
        ).lower()
        answers = {
            str(a.mock_test_question_id): {
                "selected_options": a.selected_options_json,
                "written_answer": a.written_answer,
                "word_count": a.word_count,
                "is_marked_for_review": a.is_marked_for_review,
            }
            for a in attempt.answers.all()
        }
        return Response(
            {
                "attempt": TestAttemptSummarySerializer(attempt).data,
                "questions": ActiveAttemptQuestionSerializer(questions, many=True, context={"lang_code": lang_code}).data,
                "saved_answers": answers,
            }
        )


class SaveAttemptAnswerView(APIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def patch(self, request, attempt_id):
        attempt = TestAttempt.objects.filter(id=attempt_id).first()
        if not attempt:
            return Response({"error": {"code": "NOT_FOUND", "message": "Test attempt not found.", "details": {}}}, status=404)
        self.check_object_permissions(request, attempt)
        if attempt.status != "IN_PROGRESS":
            return Response(
                {"error": {"code": "ATTEMPT_LOCKED", "message": "Submitted attempts cannot be modified.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        mtq_id = request.data.get("mock_test_question_id")
        mtq = MockTestQuestion.objects.filter(id=mtq_id, mock_test=attempt.mock_test).first()
        if not mtq:
            return Response({"error": {"code": "INVALID_QUESTION", "message": "Question not in this test.", "details": {}}}, status=400)

        ans, _ = UserTestAnswer.objects.get_or_create(attempt=attempt, mock_test_question=mtq)
        if "selected_options" in request.data:
            ans.selected_options_json = list(request.data.get("selected_options") or [])
        if "written_answer" in request.data:
            text = request.data.get("written_answer") or ""
            ans.written_answer = text
            ans.word_count = len(text.split())
        if "is_marked_for_review" in request.data:
            ans.is_marked_for_review = bool(request.data.get("is_marked_for_review"))
        if "time_spent_seconds" in request.data:
            ans.time_spent_seconds = int(request.data.get("time_spent_seconds") or 0)
        ans.save()

        return Response({"saved": True, "word_count": ans.word_count})


class SubmitAttemptView(APIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def post(self, request, attempt_id):
        attempt = TestAttempt.objects.select_related("mock_test").filter(id=attempt_id).first()
        if not attempt:
            return Response({"error": {"code": "NOT_FOUND", "message": "Test attempt not found.", "details": {}}}, status=404)
        self.check_object_permissions(request, attempt)

        if attempt.status != "IN_PROGRESS":
            return Response(TestAttemptSummarySerializer(attempt).data)

        now = timezone.now()
        attempt.submitted_at = now
        attempt.time_taken_seconds = max(int((now - attempt.started_at).total_seconds()), 1)
        attempt.is_auto_submitted = bool(request.data.get("is_auto_submitted")) or (now >= attempt.expires_at)

        if attempt.mock_test.test_type == "MCQ":
            attempt.status = "SUBMITTED"
            attempt.save(update_fields=["submitted_at", "time_taken_seconds", "is_auto_submitted", "status"])
            grade_mcq_attempt(attempt)
            attempt.refresh_from_db()
            return Response(TestAttemptSummarySerializer(attempt).data)

        attempt.status = "EVALUATING"
        attempt.save(update_fields=["submitted_at", "time_taken_seconds", "is_auto_submitted", "status"])
        evaluate_written_attempt_task.delay(str(attempt.id))
        attempt.refresh_from_db()
        return Response(TestAttemptSummarySerializer(attempt).data, status=status.HTTP_202_ACCEPTED)


class AttemptResultView(APIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get(self, request, attempt_id):
        attempt = (
            TestAttempt.objects.select_related("mock_test__job_role", "result")
            .filter(id=attempt_id)
            .first()
        )
        if not attempt:
            return Response({"error": {"code": "NOT_FOUND", "message": "Test attempt not found.", "details": {}}}, status=404)
        self.check_object_permissions(request, attempt)

        items = attempt.mock_test.test_questions.select_related("question__answer", "question__category").order_by("order_index")
        answers_map = {
            a.mock_test_question_id: a
            for a in attempt.answers.prefetch_related("evaluations").all()
        }

        prof = getattr(request.user, "profile", None)
        lang_code = (
            request.query_params.get("lang")
            or (prof.preferred_language.code if prof and prof.preferred_language else None)
            or attempt.mock_test.language.code
        ).lower()
        question_reviews = []
        for mtq in items:
            ans = answers_map.get(mtq.id)
            latest_eval = ans.evaluations.first() if ans else None
            q_ans = mtq.question.answer if hasattr(mtq.question, "answer") else None
            loc = (q_ans.localized_content_json or {}) if q_ans else {}
            block = loc.get(lang_code) or (loc.get("hi") if lang_code in ("hi", "hinglish") else {}) or loc.get("en") or {}
            question_reviews.append(
                {
                    "order_index": mtq.order_index,
                    "question_id": str(mtq.question_id),
                    "title": mtq.question.title,
                    "question_explanation": block.get("question_explanation") or (q_ans.question_explanation if q_ans else ""),
                    "simple_answer": block.get("simple_answer") or (q_ans.simple_answer if q_ans else ""),
                    "interview_answer_en": (q_ans.interview_answer_en or q_ans.detailed_answer) if q_ans else "",
                    "difficulty": mtq.question.difficulty,
                    "category": mtq.question.category.name,
                    "marks": float(mtq.marks),
                    "marks_obtained": float(ans.marks_obtained) if ans else 0.0,
                    "is_correct": ans.is_correct if ans else False,
                    "selected_options": ans.selected_options_json if ans else [],
                    "mcq_options": mtq.question.mcq_options_json,
                    "written_answer": ans.written_answer if ans else "",
                    "detailed_answer": q_ans.detailed_answer if q_ans else "",
                    "evaluation": AnswerEvaluationSerializer(latest_eval).data if latest_eval else None,
                }
            )

        return Response(
            {
                "attempt": TestAttemptSummarySerializer(attempt).data,
                "result": TestResultSerializer(attempt.result).data if hasattr(attempt, "result") else None,
                "question_reviews": question_reviews,
            }
        )
