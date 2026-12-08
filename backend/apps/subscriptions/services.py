from datetime import timedelta
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from apps.core.exceptions import FeatureNotAllowedError, QuotaExceededError
from apps.core.permissions import get_role_code
from .models import Payment, SubscriptionPlan, UserSubscription


def get_or_create_free_plan() -> SubscriptionPlan:
    plan, _ = SubscriptionPlan.objects.get_or_create(
        code="FREE",
        defaults={
            "name": "Free Plan",
            "description": "Generous starter access across all industries, languages, mock tests, and resume checks.",
            "price_monthly": 0,
            "price_yearly": 0,
            "daily_practice_limit": 300,
            "daily_ai_question_limit": 50,
            "monthly_ai_question_limit": 1500,
            "max_questions_per_request": 50,
            "monthly_mock_test_limit": 30,
            "monthly_resume_analysis_limit": 10,
            "monthly_ai_interview_limit": 10,
            "max_saved_questions": 500,
            "max_bookmarks": 500,
            "max_learning_roadmaps": 10,
            "allow_advanced_resume_analysis": False,
            "allow_written_ai_evaluation": True,
            "allow_advanced_analytics": False,
            "allow_ai_interview_simulation": False,
            "priority_ai_processing": False,
        },
    )
    return plan


def assign_default_free_subscription(user) -> UserSubscription:
    free_plan = get_or_create_free_plan()
    return UserSubscription.objects.create(
        user=user,
        plan=free_plan,
        status=UserSubscription.STATUS_ACTIVE,
        starts_at=timezone.now(),
        ends_at=None,
        auto_renew=False,
    )


def get_active_subscription(user) -> UserSubscription:
    now = timezone.now()
    sub = (
        UserSubscription.objects.select_related("plan")
        .filter(user=user, status__in=[UserSubscription.STATUS_ACTIVE, UserSubscription.STATUS_TRIAL])
        .order_by("-created_at")
        .first()
    )
    if sub and sub.ends_at and sub.ends_at < now:
        sub.status = UserSubscription.STATUS_EXPIRED
        sub.save(update_fields=["status"])
        sub = None
    if not sub:
        sub = assign_default_free_subscription(user)
    return sub


def _reset_timestamps() -> tuple:
    now = timezone.now()
    daily_reset = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    if now.month == 12:
        monthly_reset = now.replace(year=now.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        monthly_reset = now.replace(month=now.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)
    return daily_reset, monthly_reset


def _usage_counts(user) -> dict:
    from apps.mock_tests.models import MockTest
    from apps.questions.models import QuestionGenerationRequest
    from apps.resumes.models import Resume
    from apps.study.models import BookmarkedQuestion, UserQuestionProgress

    now = timezone.now()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    daily_qs = (
        QuestionGenerationRequest.objects.filter(user=user, created_at__gte=day_start)
        .exclude(status="FAILED")
        .aggregate(total=Sum("requested_count"))["total"]
        or 0
    )
    monthly_qs = (
        QuestionGenerationRequest.objects.filter(user=user, created_at__gte=month_start)
        .exclude(status="FAILED")
        .aggregate(total=Sum("requested_count"))["total"]
        or 0
    )
    daily_practiced = UserQuestionProgress.objects.filter(user=user, is_read=True, last_read_at__gte=day_start).count()
    monthly_tests = MockTest.objects.filter(user=user, created_at__gte=month_start).count()
    monthly_resumes = Resume.objects.filter(user=user, created_at__gte=month_start).count()
    bookmarks_count = BookmarkedQuestion.objects.filter(user=user).count()

    return {
        "daily_questions_used": daily_qs,
        "monthly_questions_used": monthly_qs,
        "daily_practice_used": daily_practiced,
        "monthly_mock_tests_used": monthly_tests,
        "monthly_resume_analysis_used": monthly_resumes,
        "bookmarks_used": bookmarks_count,
    }


def get_user_subscription_summary(user) -> dict:
    sub = get_active_subscription(user)
    plan = sub.plan
    usage = _usage_counts(user)
    daily_reset, monthly_reset = _reset_timestamps()
    return {
        "subscription_id": str(sub.id),
        "plan_id": str(plan.id),
        "plan_code": plan.code,
        "plan_name": plan.name,
        "status": sub.status,
        "starts_at": sub.starts_at,
        "ends_at": sub.ends_at,
        "daily_reset_at": daily_reset,
        "monthly_reset_at": monthly_reset,
        "limits": {
            "daily_practice_limit": plan.daily_practice_limit,
            "daily_ai_question_limit": plan.daily_ai_question_limit,
            "monthly_ai_question_limit": plan.monthly_ai_question_limit,
            "max_questions_per_request": plan.max_questions_per_request,
            "monthly_mock_test_limit": plan.monthly_mock_test_limit,
            "monthly_resume_analysis_limit": plan.monthly_resume_analysis_limit,
            "monthly_ai_interview_limit": plan.monthly_ai_interview_limit,
            "max_saved_questions": plan.max_saved_questions,
            "max_bookmarks": plan.max_bookmarks,
            "max_learning_roadmaps": plan.max_learning_roadmaps,
        },
        "features": {
            "allow_advanced_resume_analysis": plan.allow_advanced_resume_analysis,
            "allow_written_ai_evaluation": plan.allow_written_ai_evaluation,
            "allow_advanced_analytics": plan.allow_advanced_analytics,
            "allow_ai_interview_simulation": plan.allow_ai_interview_simulation,
            "priority_ai_processing": plan.priority_ai_processing,
        },
        "usage": usage,
        "remaining": {
            "daily_practice_remaining": max(0, plan.daily_practice_limit - usage["daily_practice_used"]),
            "daily_ai_questions_remaining": max(0, plan.daily_ai_question_limit - usage["daily_questions_used"]),
            "monthly_mock_tests_remaining": max(0, plan.monthly_mock_test_limit - usage["monthly_mock_tests_used"]),
            "monthly_resume_analysis_remaining": max(0, plan.monthly_resume_analysis_limit - usage["monthly_resume_analysis_used"]),
            "bookmarks_remaining": max(0, plan.max_bookmarks - usage["bookmarks_used"]),
        },
    }


@transaction.atomic
def enforce_question_generation_quota(user, requested_count: int) -> SubscriptionPlan:
    role_code = get_role_code(user)
    sub = get_active_subscription(user)
    sub = UserSubscription.objects.select_for_update().select_related("plan").get(id=sub.id)
    plan = sub.plan

    if role_code in ("ADMIN", "SUPER_ADMIN"):
        return plan

    if requested_count > plan.max_questions_per_request:
        raise QuotaExceededError(
            detail=f"Your {plan.name} allows at most {plan.max_questions_per_request} questions per request."
        )

    usage = _usage_counts(user)
    if usage["daily_questions_used"] + requested_count > plan.daily_ai_question_limit:
        raise QuotaExceededError(
            detail=f"Daily AI question limit ({plan.daily_ai_question_limit}) reached. Resets at UTC midnight."
        )
    if usage["monthly_questions_used"] + requested_count > plan.monthly_ai_question_limit:
        raise QuotaExceededError(
            detail=f"Monthly AI question limit ({plan.monthly_ai_question_limit}) reached."
        )
    return plan


def enforce_daily_practice_quota(user) -> None:
    if get_role_code(user) in ("ADMIN", "SUPER_ADMIN"):
        return
    sub = get_active_subscription(user)
    usage = _usage_counts(user)
    if usage["daily_practice_used"] >= sub.plan.daily_practice_limit:
        raise QuotaExceededError(
            detail=f"Daily question practice limit ({sub.plan.daily_practice_limit}) reached. Resets at UTC midnight."
        )


def enforce_bookmark_quota(user) -> None:
    if get_role_code(user) in ("ADMIN", "SUPER_ADMIN"):
        return
    sub = get_active_subscription(user)
    usage = _usage_counts(user)
    if usage["bookmarks_used"] >= sub.plan.max_bookmarks:
        raise QuotaExceededError(detail=f"Bookmark limit ({sub.plan.max_bookmarks}) reached for your {sub.plan.name}.")


def enforce_resume_analysis_quota(user) -> None:
    if get_role_code(user) in ("ADMIN", "SUPER_ADMIN"):
        return
    sub = get_active_subscription(user)
    usage = _usage_counts(user)
    if usage["monthly_resume_analysis_used"] >= sub.plan.monthly_resume_analysis_limit:
        raise QuotaExceededError(
            detail=f"Monthly resume analysis limit ({sub.plan.monthly_resume_analysis_limit}) reached for your {sub.plan.name}."
        )


@transaction.atomic
def enforce_mock_test_quota(user, test_type: str) -> SubscriptionPlan:
    role_code = get_role_code(user)
    sub = get_active_subscription(user)
    sub = UserSubscription.objects.select_for_update().select_related("plan").get(id=sub.id)
    plan = sub.plan

    if role_code in ("ADMIN", "SUPER_ADMIN"):
        return plan

    if test_type == "WRITTEN" and not plan.allow_written_ai_evaluation:
        raise FeatureNotAllowedError(detail="Written AI-evaluated mock tests require a Premium subscription.")

    usage = _usage_counts(user)
    if usage["monthly_mock_tests_used"] >= plan.monthly_mock_test_limit:
        raise QuotaExceededError(
            detail=f"Monthly mock test limit ({plan.monthly_mock_test_limit}) reached for your {plan.name}."
        )
    return plan


def enforce_feature_flag(user, flag_name: str, friendly_name: str) -> None:
    if get_role_code(user) in ("ADMIN", "SUPER_ADMIN"):
        return
    sub = get_active_subscription(user)
    if not getattr(sub.plan, flag_name, False):
        raise FeatureNotAllowedError(detail=f"{friendly_name} is available on Premium plans.")


@transaction.atomic
def initiate_subscription_checkout(user, plan: SubscriptionPlan, billing_cycle: str = "MONTHLY", provider: str = "DEMO_CHECKOUT") -> Payment:
    """Create a PENDING checkout record for paid plans; Free downgrades take effect immediately."""
    from apps.accounts.models import UserRole
    from apps.admin_ops.services import log_activity

    if plan.code == "FREE" or plan.price_monthly == 0:
        UserSubscription.objects.filter(user=user, status=UserSubscription.STATUS_ACTIVE).update(
            status=UserSubscription.STATUS_CANCELLED
        )
        sub = UserSubscription.objects.create(
            user=user, plan=plan, status=UserSubscription.STATUS_ACTIVE, starts_at=timezone.now(), ends_at=None
        )
        if get_role_code(user) not in ("ADMIN", "SUPER_ADMIN"):
            role_obj, _ = UserRole.objects.get_or_create(code=UserRole.NORMAL_USER, defaults={"name": "Normal User"})
            user.role = role_obj
            user.save(update_fields=["role"])
        log_activity(user=user, event_type="SUBSCRIPTION_SWITCHED_FREE", entity_type="UserSubscription", entity_id=str(sub.id))
        return Payment.objects.create(
            user=user, subscription=sub, amount=0, currency=plan.currency, provider="MANUAL_ADMIN", status="SUCCEEDED"
        )

    current_sub = get_active_subscription(user)
    amount = plan.price_yearly if billing_cycle == "YEARLY" else plan.price_monthly
    payment = Payment.objects.create(
        user=user,
        subscription=current_sub,
        amount=amount,
        currency=plan.currency,
        provider=provider,
        provider_transaction_id=f"PENDING-{str(current_sub.id)[:8].upper()}",
        status="PENDING",
        metadata_json={"requested_plan_id": str(plan.id), "requested_plan_code": plan.code, "billing_cycle": billing_cycle},
    )
    log_activity(
        user=user,
        event_type="SUBSCRIPTION_UPGRADE_REQUESTED",
        entity_type="Payment",
        entity_id=str(payment.id),
        metadata={"plan_code": plan.code, "billing_cycle": billing_cycle},
    )
    return payment


@transaction.atomic
def admin_activate_subscription(admin_user, target_user, plan: SubscriptionPlan, duration_days: int = 30, payment: Payment | None = None) -> UserSubscription:
    """Verified Admin / Payment-Webhook activation of a user's subscription."""
    from apps.accounts.models import UserRole
    from apps.admin_ops.services import log_activity
    from apps.notifications.services import create_notification

    UserSubscription.objects.filter(user=target_user, status=UserSubscription.STATUS_ACTIVE).update(
        status=UserSubscription.STATUS_CANCELLED
    )
    now = timezone.now()
    ends_at = None if plan.code == "FREE" else now + timedelta(days=duration_days)
    sub = UserSubscription.objects.create(
        user=target_user,
        plan=plan,
        status=UserSubscription.STATUS_ACTIVE,
        starts_at=now,
        ends_at=ends_at,
        auto_renew=False,
    )
    if payment:
        payment.subscription = sub
        payment.status = "SUCCEEDED"
        payment.save(update_fields=["subscription", "status"])
    else:
        Payment.objects.create(
            user=target_user,
            subscription=sub,
            amount=plan.price_monthly if duration_days <= 31 else plan.price_yearly,
            currency=plan.currency,
            provider="MANUAL_ADMIN",
            provider_transaction_id=f"ADMIN-{str(sub.id)[:8].upper()}",
            status="SUCCEEDED",
            metadata_json={"granted_by": admin_user.email if admin_user else "system", "duration_days": duration_days},
        )

    if get_role_code(target_user) not in ("ADMIN", "SUPER_ADMIN"):
        target_role_code = UserRole.NORMAL_USER if plan.code == "FREE" else UserRole.PREMIUM_USER
        role_obj, _ = UserRole.objects.get_or_create(
            code=target_role_code, defaults={"name": target_role_code.replace("_", " ").title()}
        )
        target_user.role = role_obj
        target_user.save(update_fields=["role"])

    log_activity(
        user=target_user,
        actor=admin_user,
        event_type="SUBSCRIPTION_ACTIVATED",
        entity_type="UserSubscription",
        entity_id=str(sub.id),
        metadata={"plan_code": plan.code, "duration_days": duration_days},
    )
    create_notification(
        user=target_user,
        category="SUBSCRIPTION",
        title=f"Subscription active: {plan.name}",
        message=f"Your account now has {plan.name} access.",
        action_url="/dashboard/subscription",
    )
    return sub
