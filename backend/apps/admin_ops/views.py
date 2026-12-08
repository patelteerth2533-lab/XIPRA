import csv
from datetime import timedelta
from django.db.models import Avg, Count, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.models import User, UserRole
from apps.accounts.serializers import UserProfileSerializer
from apps.ai_engine.models import AIPromptTemplate, AISettingsConfig, AIUsageLog
from apps.analytics.services import get_candidate_performance_analytics
from apps.core.permissions import IsAdminUserRole, IsSuperAdminRole
from apps.mock_tests.models import TestAttempt, TestResult
from apps.mock_tests.serializers import TestAttemptSummarySerializer
from apps.questions.models import Question, QuestionGenerationRequest
from apps.questions.serializers import QuestionDetailSerializer
from apps.resumes.models import Resume
from apps.resumes.serializers import ResumeSerializer
from apps.study.models import BookmarkedQuestion, PreparationSession, UserQuestionProgress
from apps.study.serializers import PreparationSessionSerializer, ReadingHistorySerializer
from apps.subscriptions.models import Payment, SubscriptionPlan, UserSubscription
from apps.subscriptions.serializers import SubscriptionPlanSerializer
from apps.subscriptions.services import admin_activate_subscription, get_user_subscription_summary
from apps.taxonomy.models import CareerField, Industry, JobRole
from apps.taxonomy.serializers import CareerFieldSerializer, IndustrySerializer, JobRoleSerializer
from .models import ActivityLog, SystemSetting
from .serializers import (
    ActivityLogSerializer,
    AdminQuestionWriteSerializer,
    AdminUserListSerializer,
    AIPromptTemplateSerializer,
    AISettingsConfigSerializer,
    AIUsageLogSerializer,
    SystemSettingSerializer,
)
from .services import log_activity


class AdminOverviewView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        now = timezone.now()
        last_30 = now - timedelta(days=30)

        total_users = User.objects.count()
        active_users = User.objects.filter(account_status=User.STATUS_ACTIVE).count()
        inactive_users = User.objects.exclude(account_status=User.STATUS_ACTIVE).count()
        new_registrations = User.objects.filter(created_at__gte=last_30).count()

        premium_users = UserSubscription.objects.filter(status="ACTIVE").exclude(plan__code="FREE").values("user_id").distinct().count()
        free_users = max(total_users - premium_users, 0)

        total_questions = Question.objects.count()
        total_read_questions = UserQuestionProgress.objects.filter(is_read=True).count()
        total_mock_tests = TestAttempt.objects.filter(status="COMPLETED").count()
        avg_score = round(float(TestResult.objects.aggregate(avg=Avg("percentage"))["avg"] or 0), 2)

        ai_stats = AIUsageLog.objects.aggregate(
            total_calls=Count("id"),
            total_tokens=Sum("total_tokens"),
            total_cost=Sum("estimated_cost_usd"),
        )

        return Response(
            {
                "users": {
                    "total": total_users,
                    "active": active_users,
                    "inactive": inactive_users,
                    "new_last_30_days": new_registrations,
                    "free": free_users,
                    "premium": premium_users,
                },
                "content": {
                    "total_questions": total_questions,
                    "total_read_events": total_read_questions,
                    "pending_review": Question.objects.filter(review_status="PENDING_REVIEW").count(),
                    "reported_questions": Question.objects.filter(report_count__gt=0).count(),
                },
                "testing": {
                    "completed_attempts": total_mock_tests,
                    "average_score_pct": avg_score,
                },
                "ai_usage": {
                    "total_calls": ai_stats["total_calls"] or 0,
                    "total_tokens": ai_stats["total_tokens"] or 0,
                    "estimated_cost_usd": float(ai_stats["total_cost"] or 0),
                },
            }
        )


class AdminUserListView(generics.ListAPIView):
    permission_classes = [IsAdminUserRole]
    serializer_class = AdminUserListSerializer
    search_fields = ["email", "full_name", "phone_number"]
    ordering_fields = ["created_at", "last_login", "full_name"]

    def get_queryset(self):
        qs = User.objects.select_related("role", "profile__industry", "profile__job_role").prefetch_related(
            "subscriptions__plan"
        )
        status_filter = self.request.query_params.get("account_status")
        role_filter = self.request.query_params.get("role")
        if status_filter:
            qs = qs.filter(account_status=status_filter)
        if role_filter:
            qs = qs.filter(role__code=role_filter)
        return qs


class AdminUserDetailView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request, user_id):
        target = (
            User.objects.select_related(
                "role",
                "profile__industry",
                "profile__career_field",
                "profile__job_role",
                "profile__experience_level",
                "profile__preferred_language",
            )
            .filter(id=user_id)
            .first()
        )
        if not target:
            return Response({"error": {"code": "NOT_FOUND", "message": "User not found.", "details": {}}}, status=404)

        resumes = Resume.objects.filter(user=target).select_related("analysis")
        gen_requests = QuestionGenerationRequest.objects.filter(user=target).aggregate(total=Sum("generated_count"))["total"] or 0
        read_progress = UserQuestionProgress.objects.filter(user=target, is_read=True).select_related(
            "question__category", "question__job_role"
        ).order_by("-last_read_at")[:25]
        bookmarks_count = BookmarkedQuestion.objects.filter(user=target).count()
        sessions = PreparationSession.objects.filter(user=target).select_related("industry", "job_role", "language")[:15]
        attempts = TestAttempt.objects.filter(user=target).select_related("mock_test__job_role", "result")[:25]
        activities = ActivityLog.objects.filter(user=target)[:30]

        return Response(
            {
                "profile": UserProfileSerializer(target.profile).data if hasattr(target, "profile") else None,
                "subscription": get_user_subscription_summary(target),
                "resumes": ResumeSerializer(resumes, many=True).data,
                "learning": {
                    "questions_generated": gen_requests,
                    "questions_read": UserQuestionProgress.objects.filter(user=target, is_read=True).count(),
                    "bookmarked_questions": bookmarks_count,
                    "recent_reading_history": ReadingHistorySerializer(read_progress, many=True).data,
                    "sessions": PreparationSessionSerializer(sessions, many=True).data,
                },
                "mock_tests": {
                    "total_attempts": attempts.count(),
                    "attempts": TestAttemptSummarySerializer(attempts, many=True).data,
                },
                "performance": get_candidate_performance_analytics(target),
                "activity_logs": ActivityLogSerializer(activities, many=True).data,
            }
        )


class AdminUserStatusUpdateView(APIView):
    permission_classes = [IsAdminUserRole]

    def patch(self, request, user_id):
        target = User.objects.filter(id=user_id).first()
        if not target:
            return Response({"error": {"code": "NOT_FOUND", "message": "User not found.", "details": {}}}, status=404)
        new_status = request.data.get("account_status")
        if new_status not in (User.STATUS_ACTIVE, User.STATUS_INACTIVE, User.STATUS_SUSPENDED):
            return Response({"error": {"code": "INVALID_STATUS", "message": "Invalid account status.", "details": {}}}, status=400)
        if target.is_superuser and request.user != target:
            return Response({"error": {"code": "FORBIDDEN", "message": "Cannot modify Super Admin status.", "details": {}}}, status=403)

        target.account_status = new_status
        target.is_active = new_status == User.STATUS_ACTIVE
        target.save(update_fields=["account_status", "is_active"])
        log_activity(
            user=target,
            actor=request.user,
            event_type="ADMIN_USER_STATUS_CHANGED",
            entity_type="User",
            entity_id=str(target.id),
            metadata={"account_status": new_status},
        )
        return Response(AdminUserListSerializer(target).data)


class AdminUserRoleUpdateView(APIView):
    permission_classes = [IsSuperAdminRole]

    def patch(self, request, user_id):
        target = User.objects.filter(id=user_id).first()
        if not target:
            return Response({"error": {"code": "NOT_FOUND", "message": "User not found.", "details": {}}}, status=404)
        role_code = request.data.get("role_code")
        role_obj = UserRole.objects.filter(code=role_code).first()
        if not role_obj:
            return Response({"error": {"code": "INVALID_ROLE", "message": "Role not found.", "details": {}}}, status=400)

        target.role = role_obj
        target.is_staff = role_code in (UserRole.ADMIN, UserRole.SUPER_ADMIN)
        target.is_superuser = role_code == UserRole.SUPER_ADMIN
        target.save(update_fields=["role", "is_staff", "is_superuser"])
        log_activity(
            user=target,
            actor=request.user,
            event_type="SUPERADMIN_ROLE_CHANGED",
            entity_type="User",
            entity_id=str(target.id),
            metadata={"role_code": role_code},
        )
        return Response(AdminUserListSerializer(target).data)


class AdminIndustryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUserRole]
    serializer_class = IndustrySerializer
    queryset = Industry.objects.all()

    def perform_destroy(self, instance):
        instance.soft_delete()


class AdminCareerFieldViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUserRole]
    serializer_class = CareerFieldSerializer
    queryset = CareerField.objects.select_related("industry").all()

    def perform_destroy(self, instance):
        instance.soft_delete()


class AdminJobRoleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUserRole]
    serializer_class = JobRoleSerializer
    queryset = JobRole.objects.select_related("career_field__industry").all()

    def perform_destroy(self, instance):
        instance.soft_delete()


class AdminQuestionViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUserRole]
    queryset = Question.objects.select_related(
        "industry", "career_field", "job_role", "experience_level", "category", "language", "answer"
    ).all()
    search_fields = ["title"]

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return AdminQuestionWriteSerializer
        return QuestionDetailSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        review_status = self.request.query_params.get("review_status")
        if review_status:
            qs = qs.filter(review_status=review_status)
        return qs

    def perform_destroy(self, instance):
        instance.soft_delete()


class AdminModerateQuestionView(APIView):
    permission_classes = [IsAdminUserRole]

    def post(self, request, question_id):
        q = Question.objects.filter(id=question_id).first()
        if not q:
            return Response({"error": {"code": "NOT_FOUND", "message": "Question not found.", "details": {}}}, status=404)
        new_status = request.data.get("review_status")
        if new_status not in ("APPROVED", "REJECTED", "OUTDATED", "DUPLICATE", "PENDING_REVIEW"):
            return Response({"error": {"code": "INVALID_STATUS", "message": "Invalid review status.", "details": {}}}, status=400)
        q.review_status = new_status
        q.reviewed_by = request.user
        q.reviewed_at = timezone.now()
        q.save(update_fields=["review_status", "reviewed_by", "reviewed_at"])
        log_activity(
            actor=request.user,
            event_type="QUESTION_MODERATED",
            entity_type="Question",
            entity_id=str(q.id),
            metadata={"review_status": new_status},
        )
        return Response({"id": str(q.id), "review_status": q.review_status})


class AdminPlanViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUserRole]
    serializer_class = SubscriptionPlanSerializer
    queryset = SubscriptionPlan.objects.all()


class AdminReportsView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        since = timezone.now() - timedelta(days=days)

        registrations_daily = list(
            User.objects.filter(created_at__gte=since)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )
        tests_daily = list(
            TestAttempt.objects.filter(started_at__gte=since, status="COMPLETED")
            .annotate(day=TruncDate("started_at"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )
        plan_distribution = list(
            UserSubscription.objects.filter(status="ACTIVE")
            .values("plan__name")
            .annotate(count=Count("id"))
        )

        if request.query_params.get("export") == "csv":
            response = HttpResponse(content_type="text/csv")
            response["Content-Disposition"] = 'attachment; filename="platform_report.csv"'
            writer = csv.writer(response)
            writer.writerow(["Date", "New Registrations"])
            for row in registrations_daily:
                writer.writerow([row["day"], row["count"]])
            return response

        return Response(
            {
                "registrations_daily": registrations_daily,
                "tests_daily": tests_daily,
                "plan_distribution": plan_distribution,
            }
        )


class AdminActivityLogListView(generics.ListAPIView):
    permission_classes = [IsAdminUserRole]
    serializer_class = ActivityLogSerializer
    search_fields = ["event_type", "user__email"]
    queryset = ActivityLog.objects.select_related("user", "actor").all()


class AdminAIUsageLogListView(generics.ListAPIView):
    permission_classes = [IsAdminUserRole]
    serializer_class = AIUsageLogSerializer
    queryset = AIUsageLog.objects.select_related("user").all()


class AdminSystemSettingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSuperAdminRole]
    serializer_class = SystemSettingSerializer
    queryset = SystemSetting.objects.all()


class AdminAIPromptTemplateViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUserRole]
    serializer_class = AIPromptTemplateSerializer
    queryset = AIPromptTemplate.objects.all()


class AdminAISettingsViewSet(viewsets.ModelViewSet):
    permission_classes = [IsSuperAdminRole]
    serializer_class = AISettingsConfigSerializer
    queryset = AISettingsConfig.objects.all()


class AdminScanDuplicateQuestionsView(APIView):
    """Safely detect and flag duplicate questions without deleting existing database records."""

    permission_classes = [IsAdminUserRole]

    def post(self, request):
        seen = {}
        flagged_ids = []
        for q in Question.objects.exclude(review_status="DUPLICATE").order_by("created_at"):
            norm = Question.compute_hash(q.title, q.job_role_id)
            if norm in seen:
                q.review_status = "DUPLICATE"
                q.reviewed_by = request.user
                q.reviewed_at = timezone.now()
                q.save(update_fields=["review_status", "reviewed_by", "reviewed_at"])
                flagged_ids.append(str(q.id))
            else:
                seen[norm] = q.id
        log_activity(
            actor=request.user,
            event_type="ADMIN_DUPLICATE_SCAN",
            entity_type="Question",
            metadata={"flagged_count": len(flagged_ids)},
        )
        return Response({"flagged_duplicates": len(flagged_ids), "flagged_question_ids": flagged_ids})


class AdminManageUserSubscriptionView(APIView):
    """Allow Admin to activate, extend, or suspend a user's subscription."""

    permission_classes = [IsAdminUserRole]

    def post(self, request, user_id):
        target = User.objects.filter(id=user_id).first()
        if not target:
            return Response({"error": {"code": "NOT_FOUND", "message": "User not found.", "details": {}}}, status=404)
        action = request.data.get("action", "ACTIVATE")
        if action == "SUSPEND":
            UserSubscription.objects.filter(user=target, status=UserSubscription.STATUS_ACTIVE).update(
                status=UserSubscription.STATUS_CANCELLED
            )
            log_activity(user=target, actor=request.user, event_type="ADMIN_SUBSCRIPTION_SUSPENDED", entity_type="User", entity_id=str(target.id))
            return Response({"message": "Active subscription suspended; user falls back to Free defaults.", "subscription": get_user_subscription_summary(target)})

        plan_id = request.data.get("plan_id")
        plan = SubscriptionPlan.objects.filter(id=plan_id, is_active=True).first()
        if not plan:
            return Response({"error": {"code": "PLAN_NOT_FOUND", "message": "Subscription plan not found.", "details": {}}}, status=404)
        duration_days = int(request.data.get("duration_days", 30) or 30)
        payment_id = request.data.get("payment_id")
        payment = Payment.objects.filter(id=payment_id, user=target).first() if payment_id else None
        admin_activate_subscription(request.user, target, plan, duration_days=duration_days, payment=payment)
        return Response({"message": f"Activated {plan.name} for {target.email}.", "subscription": get_user_subscription_summary(target)})
