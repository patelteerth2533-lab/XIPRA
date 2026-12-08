from django.db import transaction
from django.utils import timezone
from apps.admin_ops.services import log_activity
from apps.ai_engine.client import generate_questions_structured
from apps.notifications.services import create_notification
from apps.study.models import PreparationSession
from .models import Question, QuestionAnswer, QuestionGenerationRequest


def run_question_generation(request_id: str) -> None:
    gen_req = (
        QuestionGenerationRequest.objects.select_related(
            "user",
            "industry",
            "career_field",
            "job_role",
            "experience_level",
            "language",
            "category",
            "resume__analysis",
        )
        .filter(id=request_id)
        .first()
    )
    if not gen_req:
        return

    try:
        gen_req.status = "PROCESSING"
        gen_req.save(update_fields=["status"])

        resume_context = None
        if gen_req.resume and hasattr(gen_req.resume, "analysis") and gen_req.resume.analysis.status == "COMPLETED":
            analysis = gen_req.resume.analysis
            resume_context = {
                "skills": analysis.skills_json,
                "technical_skills": analysis.technical_skills_json,
                "projects": analysis.projects_json,
                "work_experience": analysis.work_experience_json,
            }

        existing_titles = list(
            Question.objects.filter(job_role=gen_req.job_role)
            .values_list("title", flat=True)[:35]
        )

        batch, model_name = generate_questions_structured(
            user=gen_req.user,
            industry_name=gen_req.industry.name,
            field_name=gen_req.career_field.name,
            role_name=gen_req.job_role.name,
            experience_name=gen_req.experience_level.name,
            language_code=gen_req.language.code,
            language_name=gen_req.language.name,
            language_hint=gen_req.language.ai_instruction_hint,
            category_name=gen_req.category.name,
            difficulty=gen_req.difficulty,
            count=gen_req.requested_count,
            resume_context=resume_context,
            existing_titles=existing_titles,
        )

        saved_count = 0
        is_personalized = resume_context is not None
        with transaction.atomic():
            for item in batch.questions:
                q_hash = Question.compute_hash(item.title, gen_req.job_role_id)
                if Question.objects.filter(normalized_hash=q_hash).exists():
                    continue
                q = Question.objects.create(
                    industry=gen_req.industry,
                    career_field=gen_req.career_field,
                    job_role=gen_req.job_role,
                    experience_level=gen_req.experience_level,
                    category=gen_req.category,
                    language=gen_req.language,
                    difficulty=gen_req.difficulty,
                    title=item.title,
                    normalized_hash=q_hash,
                    question_type="HYBRID",
                    mcq_options_json=item.mcq_options or [],
                    related_skills_json=item.related_skills,
                    technology=(item.technology or "")[:100],
                    topic=(item.topic or gen_req.category.name)[:120],
                    source_type="RESUME_PERSONALIZED" if is_personalized else "AI_GENERATED",
                    generation_request=gen_req,
                    owner_user=gen_req.user if is_personalized else None,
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
                saved_count += 1

            gen_req.generated_count = saved_count
            gen_req.status = "COMPLETED" if saved_count > 0 else "PARTIAL"
            gen_req.completed_at = timezone.now()
            gen_req.save(update_fields=["generated_count", "status", "completed_at"])

            PreparationSession.objects.create(
                user=gen_req.user,
                title=f"{gen_req.job_role.name} ({gen_req.difficulty} - {gen_req.category.name})",
                industry=gen_req.industry,
                career_field=gen_req.career_field,
                job_role=gen_req.job_role,
                experience_level=gen_req.experience_level,
                language=gen_req.language,
                resume=gen_req.resume,
                generation_request=gen_req,
                total_questions=saved_count,
            )

        log_activity(
            user=gen_req.user,
            event_type="QUESTIONS_GENERATED",
            entity_type="QuestionGenerationRequest",
            entity_id=str(gen_req.id),
            metadata={"requested": gen_req.requested_count, "generated": saved_count},
        )
        create_notification(
            user=gen_req.user,
            category="SYSTEM",
            title=f"{saved_count} interview questions ready",
            message=f"Your {gen_req.job_role.name} preparation set is ready to study.",
            action_url="/dashboard/questions",
        )
    except Exception as exc:
        gen_req.status = "FAILED"
        gen_req.error_message = str(exc)
        gen_req.save(update_fields=["status", "error_message"])
