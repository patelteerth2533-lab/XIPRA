from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from apps.admin_ops.services import log_activity
from apps.ai_engine.client import evaluate_written_answer_structured, generate_questions_structured
from apps.notifications.services import create_notification
from apps.questions.models import Question, QuestionAnswer, QuestionCategory
from apps.resumes.models import Resume
from apps.taxonomy.models import ExperienceLevel
from .models import AnswerEvaluation, MockTest, MockTestQuestion, TestAttempt, TestResult, UserTestAnswer


@transaction.atomic
def create_custom_mock_test(user, validated_data: dict) -> MockTest:
    industry = validated_data["industry"]
    job_role = validated_data["job_role"]
    language = validated_data["language"]
    difficulty = validated_data["difficulty"]
    categories = validated_data.get("categories", [])
    question_count = validated_data["question_count"]
    test_type = validated_data["test_type"]
    is_resume_based = validated_data.get("is_resume_based", False)

    qs = Question.objects.filter(
        review_status="APPROVED",
        job_role=job_role,
        language=language,
    ).filter(Q(owner_user__isnull=True) | Q(owner_user=user))

    if difficulty != "MIXED":
        qs = qs.filter(difficulty=difficulty)
    if categories:
        qs = qs.filter(category_id__in=categories)
    if is_resume_based:
        resume_qs = qs.filter(source_type="RESUME_PERSONALIZED", owner_user=user)
        if resume_qs.exists():
            qs = resume_qs

    selected = list(qs.order_by("?")[:question_count])

    # Top up with AI-generated questions if question bank has fewer than requested
    if len(selected) < question_count:
        needed = question_count - len(selected)
        default_cat = (
            QuestionCategory.objects.filter(id__in=categories).first()
            if categories
            else QuestionCategory.objects.filter(is_active=True).first()
        )
        profile = getattr(user, "profile", None)
        exp_level = (
            profile.experience_level
            if profile and profile.experience_level
            else ExperienceLevel.objects.order_by("display_order").first()
        )
        resume_context = None
        if is_resume_based:
            active_resume = Resume.objects.filter(user=user, is_active=True).select_related("analysis").first()
            if active_resume and hasattr(active_resume, "analysis") and active_resume.analysis.status == "COMPLETED":
                resume_context = {
                    "skills": active_resume.analysis.skills_json,
                    "technical_skills": active_resume.analysis.technical_skills_json,
                    "projects": active_resume.analysis.projects_json,
                }

        batch, model_name = generate_questions_structured(
            user=user,
            industry_name=industry.name,
            field_name=job_role.career_field.name,
            role_name=job_role.name,
            experience_name=exp_level.name if exp_level else "Intermediate",
            language_code=language.code,
            language_name=language.name,
            language_hint=language.ai_instruction_hint,
            category_name=default_cat.name if default_cat else "Technical",
            difficulty="MEDIUM" if difficulty == "MIXED" else difficulty,
            count=needed,
            resume_context=resume_context,
            existing_titles=[q.title for q in selected],
        )
        for item in batch.questions:
            q_hash = Question.compute_hash(item.title, job_role.id)
            existing_q = Question.objects.filter(normalized_hash=q_hash).first()
            if existing_q:
                if existing_q not in selected:
                    selected.append(existing_q)
                continue
            q = Question.objects.create(
                industry=industry,
                career_field=job_role.career_field,
                job_role=job_role,
                experience_level=exp_level,
                category=default_cat,
                language=language,
                difficulty="MEDIUM" if difficulty == "MIXED" else difficulty,
                title=item.title,
                normalized_hash=q_hash,
                question_type="HYBRID",
                mcq_options_json=item.mcq_options or [],
                related_skills_json=item.related_skills,
                technology=(item.technology or "")[:100],
                topic=(item.topic or (default_cat.name if default_cat else "General"))[:120],
                source_type="RESUME_PERSONALIZED" if resume_context else "AI_GENERATED",
                owner_user=user if resume_context else None,
                ai_model_used=model_name,
                review_status="APPROVED",
            )
            loc_dict = {k: v.model_dump() for k, v in item.localized_content.items()}
            QuestionAnswer.objects.create(
                question=q,
                question_explanation=item.question_explanation,
                simple_answer=item.simple_answer,
                interview_answer_en=item.interview_answer_en,
                detailed_answer=item.detailed_answer or item.interview_answer_en,
                simple_explanation=item.simple_explanation or item.simple_answer,
                technical_explanation=item.technical_explanation,
                real_world_example=item.real_world_example,
                practical_example=item.practical_example or item.real_world_example,
                code_example=item.code_example,
                common_mistakes=item.common_mistakes,
                interview_tips=item.interview_tips,
                important_points=item.important_points,
                related_topics=item.related_topics or item.related_skills,
                localized_content_json=loc_dict,
            )
            selected.append(q)

    marks_per_q = Decimal("10.00") if test_type == "WRITTEN" else Decimal("1.00")
    total_marks = marks_per_q * len(selected)
    mock_test = MockTest.objects.create(
        user=user,
        title=validated_data["title"],
        test_type=test_type,
        industry=industry,
        job_role=job_role,
        language=language,
        difficulty=difficulty,
        categories_json=[str(c) for c in categories],
        question_count=len(selected),
        duration_minutes=validated_data["duration_minutes"],
        total_marks=total_marks,
        is_resume_based=is_resume_based,
    )
    for idx, q in enumerate(selected, start=1):
        MockTestQuestion.objects.create(
            mock_test=mock_test,
            question=q,
            order_index=idx,
            marks=marks_per_q,
        )

    log_activity(
        user=user,
        event_type="MOCK_TEST_CREATED",
        entity_type="MockTest",
        entity_id=str(mock_test.id),
        metadata={"test_type": test_type, "question_count": len(selected)},
    )
    return mock_test


def _build_test_result(attempt: TestAttempt) -> TestResult:
    items = list(
        attempt.mock_test.test_questions.select_related("question__category", "question__answer").order_by("order_index")
    )
    answers_map = {a.mock_test_question_id: a for a in attempt.answers.all()}

    total_questions = len(items)
    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0
    total_marks = Decimal("0.00")
    obtained_marks = Decimal("0.00")

    topic_stats = defaultdict(lambda: {"total": 0, "correct": 0, "marks": Decimal("0"), "obtained": Decimal("0")})
    diff_stats = defaultdict(lambda: {"total": 0, "correct": 0, "marks": Decimal("0"), "obtained": Decimal("0")})

    for mtq in items:
        total_marks += mtq.marks
        cat_name = mtq.question.category.name
        diff = mtq.question.difficulty
        topic_stats[cat_name]["total"] += 1
        topic_stats[cat_name]["marks"] += mtq.marks
        diff_stats[diff]["total"] += 1
        diff_stats[diff]["marks"] += mtq.marks

        ans = answers_map.get(mtq.id)
        is_answered = False
        if ans:
            if attempt.mock_test.test_type == "MCQ":
                is_answered = bool(ans.selected_options_json)
            else:
                is_answered = bool((ans.written_answer or "").strip())

        if not is_answered:
            unanswered_count += 1
            continue

        obtained_marks += ans.marks_obtained
        topic_stats[cat_name]["obtained"] += ans.marks_obtained
        diff_stats[diff]["obtained"] += ans.marks_obtained

        if ans.is_correct:
            correct_count += 1
            topic_stats[cat_name]["correct"] += 1
            diff_stats[diff]["correct"] += 1
        else:
            incorrect_count += 1

    percentage = (obtained_marks / total_marks * Decimal("100")) if total_marks > 0 else Decimal("0.00")
    avg_time = Decimal(str(round(attempt.time_taken_seconds / max(total_questions, 1), 2)))

    topic_breakdown = []
    strong_topics = []
    weak_topics = []
    for topic, st in topic_stats.items():
        pct = float(round((st["obtained"] / st["marks"]) * 100, 1)) if st["marks"] > 0 else 0.0
        topic_breakdown.append({"topic": topic, "total": st["total"], "correct": st["correct"], "percentage": pct})
        if pct >= 70:
            strong_topics.append(topic)
        else:
            weak_topics.append(topic)

    difficulty_breakdown = [
        {
            "difficulty": diff,
            "total": st["total"],
            "correct": st["correct"],
            "percentage": float(round((st["obtained"] / st["marks"]) * 100, 1)) if st["marks"] > 0 else 0.0,
        }
        for diff, st in diff_stats.items()
    ]

    return TestResult.objects.create(
        attempt=attempt,
        total_questions=total_questions,
        correct_count=correct_count,
        incorrect_count=incorrect_count,
        unanswered_count=unanswered_count,
        total_marks=total_marks,
        obtained_marks=obtained_marks,
        percentage=round(percentage, 2),
        avg_time_per_question_seconds=avg_time,
        topic_breakdown_json=topic_breakdown,
        difficulty_breakdown_json=difficulty_breakdown,
        strong_topics_json=strong_topics,
        weak_topics_json=weak_topics,
    )


@transaction.atomic
def grade_mcq_attempt(attempt: TestAttempt) -> TestResult:
    items = attempt.mock_test.test_questions.select_related("question").all()
    answers_map = {a.mock_test_question_id: a for a in attempt.answers.all()}

    for mtq in items:
        ans = answers_map.get(mtq.id)
        if not ans or not ans.selected_options_json:
            continue
        correct_keys = sorted(
            opt["key"] for opt in (mtq.question.mcq_options_json or []) if opt.get("is_correct")
        )
        selected_keys = sorted(str(k) for k in ans.selected_options_json)
        is_correct = bool(correct_keys) and selected_keys == correct_keys
        ans.is_correct = is_correct
        ans.marks_obtained = mtq.marks if is_correct else Decimal("0.00")
        ans.save(update_fields=["is_correct", "marks_obtained"])

    result = _build_test_result(attempt)
    attempt.status = "COMPLETED"
    attempt.save(update_fields=["status"])

    log_activity(
        user=attempt.user,
        event_type="MCQ_TEST_COMPLETED",
        entity_type="TestAttempt",
        entity_id=str(attempt.id),
        metadata={"percentage": float(result.percentage)},
    )
    create_notification(
        user=attempt.user,
        category="TEST_RESULT",
        title=f"Mock Test Result: {result.percentage}%",
        message=f"You scored {result.obtained_marks}/{result.total_marks} on '{attempt.mock_test.title}'.",
        action_url=f"/dashboard/results/{attempt.id}",
    )
    return result


def evaluate_written_attempt(attempt_id: str) -> None:
    attempt = (
        TestAttempt.objects.select_related("mock_test__language", "user")
        .filter(id=attempt_id)
        .first()
    )
    if not attempt:
        return

    items = attempt.mock_test.test_questions.select_related("question__answer").all()
    answers_map = {a.mock_test_question_id: a for a in attempt.answers.all()}
    language_name = attempt.mock_test.language.name

    for mtq in items:
        ans, _ = UserTestAnswer.objects.get_or_create(attempt=attempt, mock_test_question=mtq)
        ref_answer = mtq.question.answer.detailed_answer if hasattr(mtq.question, "answer") else ""
        evaluation, model_name = evaluate_written_answer_structured(
            user=attempt.user,
            question_title=mtq.question.title,
            reference_answer=ref_answer,
            candidate_answer=ans.written_answer,
            language_name=language_name,
        )
        AnswerEvaluation.objects.create(
            user_test_answer=ans,
            version=ans.evaluations.count() + 1,
            accuracy_score=Decimal(str(evaluation.accuracy_score)),
            technical_correctness_score=Decimal(str(evaluation.technical_correctness_score)),
            completeness_score=Decimal(str(evaluation.completeness_score)),
            relevance_score=Decimal(str(evaluation.relevance_score)),
            clarity_score=Decimal(str(evaluation.clarity_score)),
            practical_understanding_score=Decimal(str(evaluation.practical_understanding_score)),
            overall_score=Decimal(str(evaluation.overall_score)),
            factual_vs_style_notes=evaluation.factual_vs_style_notes,
            feedback=evaluation.feedback,
            suggested_improvements=evaluation.suggested_improvements,
            better_sample_answer=evaluation.better_sample_answer,
            ai_model_used=model_name,
        )
        scaled_marks = round((Decimal(str(evaluation.overall_score)) / Decimal("10.0")) * mtq.marks, 2)
        ans.marks_obtained = scaled_marks
        ans.is_correct = evaluation.overall_score >= 6.0
        ans.save(update_fields=["marks_obtained", "is_correct"])

    with transaction.atomic():
        if not hasattr(attempt, "result"):
            result = _build_test_result(attempt)
        else:
            result = attempt.result
        attempt.status = "COMPLETED"
        attempt.save(update_fields=["status"])

    log_activity(
        user=attempt.user,
        event_type="WRITTEN_TEST_EVALUATED",
        entity_type="TestAttempt",
        entity_id=str(attempt.id),
        metadata={"percentage": float(result.percentage)},
    )
    create_notification(
        user=attempt.user,
        category="TEST_RESULT",
        title=f"AI Written Evaluation Ready: {result.percentage}%",
        message=f"Your written mock test '{attempt.mock_test.title}' has been evaluated.",
        action_url=f"/dashboard/results/{attempt.id}",
    )
