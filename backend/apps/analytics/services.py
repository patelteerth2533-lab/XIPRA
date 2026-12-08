from collections import defaultdict
from datetime import timedelta
from django.db.models import Avg, Max, Q, Sum
from django.utils import timezone
from apps.admin_ops.models import ActivityLog
from apps.mock_tests.models import TestAttempt, TestResult
from apps.questions.models import Question, QuestionGenerationRequest
from apps.resumes.models import Resume
from apps.study.models import BookmarkedQuestion, UserQuestionProgress
from apps.subscriptions.services import get_user_subscription_summary


def compute_user_learning_stats(user) -> dict:
    """Compute genuine learning streak, hours, read counts, and test averages from DB."""
    now = timezone.now()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    read_qs = UserQuestionProgress.objects.filter(user=user, is_read=True)
    total_read = read_qs.count()
    read_today = read_qs.filter(last_read_at__gte=day_start).count()
    study_seconds = read_qs.aggregate(total=Sum("time_spent_seconds"))["total"] or 0

    completed_attempts = TestAttempt.objects.filter(user=user, status="COMPLETED")
    tests_completed = completed_attempts.count()
    test_seconds = completed_attempts.aggregate(total=Sum("time_taken_seconds"))["total"] or 0
    total_learning_hours = round((study_seconds + test_seconds) / 3600.0, 2)

    agg = TestResult.objects.filter(attempt__user=user).aggregate(
        avg_score=Avg("percentage"),
        best_score=Max("percentage"),
    )
    avg_score = round(float(agg["avg_score"] or 0), 2)
    best_score = round(float(agg["best_score"] or 0), 2)

    # Calculate consecutive active study/test days ending today or yesterday
    active_dates = set()
    for dt in read_qs.exclude(last_read_at__isnull=True).values_list("last_read_at", flat=True):
        active_dates.add(dt.date())
    for dt in completed_attempts.values_list("started_at", flat=True):
        active_dates.add(dt.date())

    streak = 0
    cursor = now.date()
    if cursor not in active_dates:
        cursor = cursor - timedelta(days=1)
    while cursor in active_dates:
        streak += 1
        cursor -= timedelta(days=1)

    generated_count = (
        QuestionGenerationRequest.objects.filter(user=user).aggregate(total=Sum("generated_count"))["total"] or 0
    )
    accessible_questions = Question.objects.filter(
        Q(owner_user=user) | Q(generation_request__user=user)
    ).count()
    denom = max(accessible_questions, generated_count, 1)
    overall_progress_pct = min(100, round((total_read / denom) * 100)) if (accessible_questions or generated_count or total_read) else 0

    return {
        "total_questions_practiced": total_read,
        "read_today": read_today,
        "mock_tests_completed": tests_completed,
        "average_test_score": avg_score,
        "best_test_score": best_score,
        "current_learning_streak": streak,
        "total_learning_hours": total_learning_hours,
        "overall_learning_progress_pct": overall_progress_pct,
    }


def get_candidate_dashboard_summary(user) -> dict:
    profile = getattr(user, "profile", None)
    stats = compute_user_learning_stats(user)
    generated_count = (
        QuestionGenerationRequest.objects.filter(user=user).aggregate(total=Sum("generated_count"))["total"] or 0
    )
    bookmarked_count = BookmarkedQuestion.objects.filter(user=user).count()

    weak_counter = defaultdict(int)
    strong_counter = defaultdict(int)
    for res in TestResult.objects.filter(attempt__user=user):
        for t in res.weak_topics_json or []:
            weak_counter[t] += 1
        for t in res.strong_topics_json or []:
            strong_counter[t] += 1

    weak_topics = [k for k, _ in sorted(weak_counter.items(), key=lambda kv: -kv[1])[:5]]
    strong_topics = [k for k, _ in sorted(strong_counter.items(), key=lambda kv: -kv[1])[:5]]

    recent_activities = list(
        ActivityLog.objects.filter(user=user)
        .values("id", "event_type", "entity_type", "metadata_json", "created_at")[:10]
    )

    # Recommended unread questions tailored to role/experience (EASY default for beginners)
    read_ids = UserQuestionProgress.objects.filter(user=user, is_read=True).values_list("question_id", flat=True)
    rec_qs = (
        Question.objects.filter(review_status="APPROVED")
        .filter(Q(owner_user__isnull=True) | Q(owner_user=user))
        .exclude(id__in=read_ids)
        .select_related("job_role", "category")
    )
    if profile and profile.job_role_id:
        role_matches = rec_qs.filter(job_role_id=profile.job_role_id)
        if role_matches.exists():
            rec_qs = role_matches
    if not profile or not profile.experience_level or profile.experience_level.code in ("STUDENT", "FRESHER", "ENTRY"):
        easy_matches = rec_qs.filter(difficulty="EASY")
        if easy_matches.exists():
            rec_qs = easy_matches

    recommended_questions = [
        {
            "id": str(q.id),
            "title": q.title,
            "difficulty": q.difficulty,
            "job_role_name": q.job_role.name,
            "category_name": q.category.name,
            "technology": q.technology,
        }
        for q in rec_qs[:5]
    ]

    has_resume = Resume.objects.filter(user=user, is_active=True).exists()
    next_steps = []
    if not (profile and profile.industry_id and profile.job_role_id):
        next_steps.append({"title": "Select Target Industry & Role", "path": "/dashboard/career"})
    if not has_resume:
        next_steps.append({"title": "Upload Resume for Personalized Questions", "path": "/dashboard/resume"})
    if generated_count == 0:
        next_steps.append({"title": "Generate Your First AI Question Set", "path": "/dashboard/prepare"})
    elif stats["total_questions_practiced"] < generated_count:
        next_steps.append({"title": "Continue Studying Unread Questions", "path": "/dashboard/questions"})
    if stats["mock_tests_completed"] == 0:
        next_steps.append({"title": "Attempt a Timed Mock Test", "path": "/dashboard/mock-tests"})
    if weak_topics:
        next_steps.append({"title": f"Review Weak Topic: {weak_topics[0]}", "path": "/dashboard/questions"})

    return {
        "career": {
            "industry": profile.industry.name if profile and profile.industry else None,
            "career_field": profile.career_field.name if profile and profile.career_field else None,
            "job_role": profile.job_role.name if profile and profile.job_role else None,
            "experience_level": profile.experience_level.name if profile and profile.experience_level else None,
            "preferred_language": profile.preferred_language.name if profile and profile.preferred_language else "English",
            "preferred_language_code": profile.preferred_language.code if profile and profile.preferred_language else "en",
        },
        "subscription": get_user_subscription_summary(user),
        "kpis": {
            "total_questions_generated": generated_count,
            "total_questions_read": stats["total_questions_practiced"],
            "read_today": stats["read_today"],
            "bookmarked_questions": bookmarked_count,
            "total_mock_tests": stats["mock_tests_completed"],
            "average_test_score": stats["average_test_score"],
            "best_test_score": stats["best_test_score"],
            "preparation_progress_pct": stats["overall_learning_progress_pct"],
            "current_learning_streak": stats["current_learning_streak"],
            "total_learning_hours": stats["total_learning_hours"],
        },
        "weak_topics": weak_topics,
        "strong_topics": strong_topics,
        "recommended_questions": recommended_questions,
        "recent_activities": recent_activities,
        "suggested_next_steps": next_steps[:4],
    }


def get_candidate_performance_analytics(user) -> dict:
    attempts = (
        TestAttempt.objects.filter(user=user, status="COMPLETED")
        .select_related("mock_test", "result")
        .order_by("started_at")
    )
    score_trend = []
    topic_agg = defaultdict(lambda: {"total": 0, "correct": 0, "pct_sum": 0.0, "count": 0})
    diff_agg = defaultdict(lambda: {"total": 0, "correct": 0, "pct_sum": 0.0, "count": 0})

    for att in attempts:
        if not hasattr(att, "result"):
            continue
        res = att.result
        score_trend.append(
            {
                "attempt_id": str(att.id),
                "test_title": att.mock_test.title,
                "test_type": att.mock_test.test_type,
                "date": att.started_at.strftime("%Y-%m-%d"),
                "percentage": float(res.percentage),
                "obtained_marks": float(res.obtained_marks),
                "total_marks": float(res.total_marks),
            }
        )
        for item in res.topic_breakdown_json or []:
            t = item["topic"]
            topic_agg[t]["total"] += item["total"]
            topic_agg[t]["correct"] += item["correct"]
            topic_agg[t]["pct_sum"] += item["percentage"]
            topic_agg[t]["count"] += 1
        for item in res.difficulty_breakdown_json or []:
            d = item["difficulty"]
            diff_agg[d]["total"] += item["total"]
            diff_agg[d]["correct"] += item["correct"]
            diff_agg[d]["pct_sum"] += item["percentage"]
            diff_agg[d]["count"] += 1

    topic_performance = [
        {
            "topic": topic,
            "total_questions": st["total"],
            "correct": st["correct"],
            "avg_percentage": round(st["pct_sum"] / max(st["count"], 1), 1),
        }
        for topic, st in topic_agg.items()
    ]
    difficulty_performance = [
        {
            "difficulty": diff,
            "total_questions": st["total"],
            "correct": st["correct"],
            "avg_percentage": round(st["pct_sum"] / max(st["count"], 1), 1),
        }
        for diff, st in diff_agg.items()
    ]

    return {
        "score_trend": score_trend,
        "topic_performance": topic_performance,
        "difficulty_performance": difficulty_performance,
    }
