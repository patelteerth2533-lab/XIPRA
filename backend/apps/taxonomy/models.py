from django.conf import settings
from django.db import models
from apps.core.models import SoftDeleteModel, TimeStampedModel, UUIDTimeStampedModel


class Industry(UUIDTimeStampedModel, SoftDeleteModel):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=60, blank=True, default="briefcase")
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name_plural = "Industries"

    def __str__(self):
        return self.name


class CareerField(UUIDTimeStampedModel, SoftDeleteModel):
    industry = models.ForeignKey(Industry, on_delete=models.CASCADE, related_name="fields")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["industry", "slug"], name="uniq_field_industry_slug"),
        ]

    def __str__(self):
        return f"{self.industry.name} -> {self.name}"


class JobRole(UUIDTimeStampedModel, SoftDeleteModel):
    career_field = models.ForeignKey(CareerField, on_delete=models.CASCADE, related_name="roles")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)
    description = models.TextField(blank=True)
    typical_skills = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["career_field", "slug"], name="uniq_role_field_slug"),
        ]

    def __str__(self):
        return self.name


class ExperienceLevel(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=80)
    min_years = models.PositiveIntegerField(default=0)
    max_years = models.PositiveIntegerField(null=True, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order"]

    def __str__(self):
        return self.name


class Language(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=60)
    native_name = models.CharField(max_length=60, blank=True)
    ai_instruction_hint = models.TextField(
        blank=True,
        help_text="Guidance passed to AI to preserve technical keywords while writing in this language.",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_default", "name"]

    def __str__(self):
        return self.name


class Skill(UUIDTimeStampedModel):
    CATEGORY_CHOICES = [
        ("TECHNICAL", "Technical"),
        ("TOOL", "Tool / Platform"),
        ("DOMAIN", "Domain Knowledge"),
        ("SOFT_SKILL", "Soft Skill"),
    ]
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="DOMAIN")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserSkill(UUIDTimeStampedModel):
    PROFICIENCY_CHOICES = [
        ("BEGINNER", "Beginner"),
        ("INTERMEDIATE", "Intermediate"),
        ("ADVANCED", "Advanced"),
    ]
    SOURCE_CHOICES = [
        ("MANUAL", "Manual"),
        ("RESUME_EXTRACTED", "Resume Extracted"),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="user_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="user_links")
    proficiency = models.CharField(max_length=20, choices=PROFICIENCY_CHOICES, default="INTERMEDIATE")
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="MANUAL")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "skill"], name="uniq_user_skill"),
        ]

    def __str__(self):
        return f"{self.user_id} - {self.skill.name}"
