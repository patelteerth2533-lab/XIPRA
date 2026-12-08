import hashlib
from django.conf import settings
from django.db import models
from apps.core.models import SoftDeleteModel, UUIDTimeStampedModel


class QuestionCategory(models.Model):
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "Question Categories"

    def __str__(self):
        return self.name


class QuestionGenerationRequest(UUIDTimeStampedModel):
    DIFFICULTY_CHOICES = [("EASY", "Easy"), ("MEDIUM", "Medium"), ("HARD", "Hard"), ("EXPERT", "Expert")]
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("PROCESSING", "Processing"),
        ("COMPLETED", "Completed"),
        ("PARTIAL", "Partial"),
        ("FAILED", "Failed"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="question_requests")
    industry = models.ForeignKey("taxonomy.Industry", on_delete=models.PROTECT)
    career_field = models.ForeignKey("taxonomy.CareerField", on_delete=models.PROTECT)
    job_role = models.ForeignKey("taxonomy.JobRole", on_delete=models.PROTECT)
    experience_level = models.ForeignKey("taxonomy.ExperienceLevel", on_delete=models.PROTECT)
    language = models.ForeignKey("taxonomy.Language", on_delete=models.PROTECT)
    category = models.ForeignKey(QuestionCategory, on_delete=models.PROTECT)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES)
    resume = models.ForeignKey("resumes.Resume", on_delete=models.SET_NULL, null=True, blank=True)
    requested_count = models.PositiveIntegerField()
    generated_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING", db_index=True)
    celery_task_id = models.CharField(max_length=120, blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class Question(UUIDTimeStampedModel, SoftDeleteModel):
    DIFFICULTY_CHOICES = [("EASY", "Easy"), ("MEDIUM", "Medium"), ("HARD", "Hard"), ("EXPERT", "Expert")]
    QUESTION_TYPE_CHOICES = [("STUDY", "Study"), ("MCQ", "MCQ"), ("WRITTEN", "Written"), ("HYBRID", "Hybrid")]
    SOURCE_CHOICES = [
        ("AI_GENERATED", "AI Generated"),
        ("ADMIN_CURATED", "Admin Curated"),
        ("RESUME_PERSONALIZED", "Resume Personalized"),
    ]
    REVIEW_CHOICES = [
        ("PENDING_REVIEW", "Pending Review"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("OUTDATED", "Outdated"),
        ("DUPLICATE", "Duplicate"),
    ]

    industry = models.ForeignKey("taxonomy.Industry", on_delete=models.PROTECT, related_name="questions")
    career_field = models.ForeignKey("taxonomy.CareerField", on_delete=models.PROTECT, related_name="questions")
    job_role = models.ForeignKey("taxonomy.JobRole", on_delete=models.PROTECT, related_name="questions")
    experience_level = models.ForeignKey("taxonomy.ExperienceLevel", on_delete=models.PROTECT, related_name="questions")
    category = models.ForeignKey(QuestionCategory, on_delete=models.PROTECT, related_name="questions")
    language = models.ForeignKey("taxonomy.Language", on_delete=models.PROTECT, related_name="questions")
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, db_index=True)
    title = models.TextField()
    normalized_hash = models.CharField(max_length=64, db_index=True)
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES, default="HYBRID")
    mcq_options_json = models.JSONField(default=list, blank=True)
    related_skills_json = models.JSONField(default=list, blank=True)
    technology = models.CharField(max_length=100, blank=True, default="", db_index=True)
    topic = models.CharField(max_length=120, blank=True, default="", db_index=True)
    company_tag = models.CharField(max_length=100, blank=True, default="")
    source_type = models.CharField(max_length=30, choices=SOURCE_CHOICES, default="AI_GENERATED")
    generation_request = models.ForeignKey(
        QuestionGenerationRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name="questions"
    )
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="private_questions"
    )
    ai_model_used = models.CharField(max_length=100, blank=True, default="")
    review_status = models.CharField(max_length=20, choices=REVIEW_CHOICES, default="APPROVED", db_index=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_questions"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    report_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["job_role", "language", "difficulty", "review_status"]),
            models.Index(fields=["owner_user", "-created_at"]),
        ]

    @staticmethod
    def compute_hash(title: str, role_id, language_id=None) -> str:
        normalized = " ".join((title or "").lower().split())
        raw = f"{role_id}:{normalized}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def save(self, *args, **kwargs):
        if not self.normalized_hash:
            self.normalized_hash = self.compute_hash(self.title, self.job_role_id, self.language_id)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title[:80]


class QuestionAnswer(UUIDTimeStampedModel):
    question = models.OneToOneField(Question, on_delete=models.CASCADE, related_name="answer")
    question_explanation = models.TextField(blank=True, default="")
    simple_answer = models.TextField(blank=True, default="")
    interview_answer_en = models.TextField(blank=True, default="")
    detailed_answer = models.TextField()
    simple_explanation = models.TextField(blank=True, default="")
    technical_explanation = models.TextField(blank=True, default="")
    real_world_example = models.TextField(blank=True, default="")
    practical_example = models.TextField(blank=True, default="")
    code_example = models.TextField(null=True, blank=True)
    common_mistakes = models.TextField(blank=True, default="")
    interview_tips = models.TextField(blank=True, default="")
    important_points = models.JSONField(default=list, blank=True)
    related_topics = models.JSONField(default=list, blank=True)
    localized_content_json = models.JSONField(default=dict, blank=True)
