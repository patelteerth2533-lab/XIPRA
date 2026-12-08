import os
import uuid
from django.conf import settings
from django.db import models
from apps.core.models import SoftDeleteModel, UUIDTimeStampedModel


def private_resume_upload_path(instance, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    return f"private_resumes/{instance.user_id}/{uuid.uuid4().hex}{ext}"


class Resume(UUIDTimeStampedModel, SoftDeleteModel):
    FILE_TYPE_CHOICES = [("PDF", "PDF"), ("DOCX", "DOCX")]
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("PROCESSING", "Processing"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resumes")
    original_filename = models.CharField(max_length=255)
    file = models.FileField(upload_to=private_resume_upload_path)
    file_type = models.CharField(max_length=10, choices=FILE_TYPE_CHOICES)
    file_size_bytes = models.BigIntegerField()
    sha256_hash = models.CharField(max_length=64, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    extraction_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    raw_text = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.original_filename} ({self.user.email})"


class ResumeAnalysis(UUIDTimeStampedModel):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    resume = models.OneToOneField(Resume, on_delete=models.CASCADE, related_name="analysis")
    extracted_name = models.CharField(max_length=150, blank=True, default="")
    education_json = models.JSONField(default=list, blank=True)
    skills_json = models.JSONField(default=list, blank=True)
    technical_skills_json = models.JSONField(default=list, blank=True)
    work_experience_json = models.JSONField(default=list, blank=True)
    projects_json = models.JSONField(default=list, blank=True)
    certifications_json = models.JSONField(default=list, blank=True)
    achievements_json = models.JSONField(default=list, blank=True)
    keywords_json = models.JSONField(default=list, blank=True)
    suggested_roles_json = models.JSONField(default=list, blank=True)
    missing_skills_json = models.JSONField(default=list, blank=True)
    improvement_suggestions_json = models.JSONField(default=list, blank=True)
    ai_model_used = models.CharField(max_length=100, blank=True, default="")
    analyzed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    error_message = models.TextField(blank=True, default="")

    def __str__(self):
        return f"Analysis({self.resume.original_filename})"
