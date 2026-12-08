from django.conf import settings
from django.db import models
from apps.core.models import UUIDTimeStampedModel


class PreparationSession(UUIDTimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="prep_sessions")
    title = models.CharField(max_length=180)
    industry = models.ForeignKey("taxonomy.Industry", on_delete=models.PROTECT)
    career_field = models.ForeignKey("taxonomy.CareerField", on_delete=models.PROTECT)
    job_role = models.ForeignKey("taxonomy.JobRole", on_delete=models.PROTECT)
    experience_level = models.ForeignKey("taxonomy.ExperienceLevel", on_delete=models.PROTECT)
    language = models.ForeignKey("taxonomy.Language", on_delete=models.PROTECT)
    resume = models.ForeignKey("resumes.Resume", on_delete=models.SET_NULL, null=True, blank=True)
    generation_request = models.ForeignKey(
        "questions.QuestionGenerationRequest", on_delete=models.SET_NULL, null=True, blank=True
    )
    total_questions = models.PositiveIntegerField(default=0)
    last_accessed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]


class UserQuestionProgress(UUIDTimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="question_progress")
    question = models.ForeignKey("questions.Question", on_delete=models.CASCADE, related_name="user_progress")
    session = models.ForeignKey(PreparationSession, on_delete=models.SET_NULL, null=True, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_count = models.PositiveIntegerField(default=0)
    first_read_at = models.DateTimeField(null=True, blank=True)
    last_read_at = models.DateTimeField(null=True, blank=True)
    time_spent_seconds = models.PositiveIntegerField(default=0)
    needs_revision = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "question"], name="uniq_user_question_progress"),
        ]
        indexes = [models.Index(fields=["user", "is_read", "-last_read_at"])]


class BookmarkedQuestion(UUIDTimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookmarks")
    question = models.ForeignKey("questions.Question", on_delete=models.CASCADE, related_name="bookmarked_by")
    note = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "question"], name="uniq_user_bookmark"),
        ]


class QuestionReport(UUIDTimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="question_reports")
    question = models.ForeignKey("questions.Question", on_delete=models.CASCADE, related_name="reports")
    reason = models.TextField()
    status = models.CharField(max_length=20, default="OPEN")

    class Meta:
        ordering = ["-created_at"]
