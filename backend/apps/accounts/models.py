import uuid
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from apps.core.models import SoftDeleteModel, TimeStampedModel, UUIDTimeStampedModel


class UserRole(models.Model):
    NORMAL_USER = "NORMAL_USER"
    PREMIUM_USER = "PREMIUM_USER"
    ADMIN = "ADMIN"
    SUPER_ADMIN = "SUPER_ADMIN"

    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    permissions_json = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.code


class UserManager(BaseUserManager):
    def create_user(self, email, full_name, password=None, **extra_fields):
        if not email:
            raise ValueError("Email address is required.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, full_name=full_name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, full_name, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_email_verified", True)
        extra_fields.setdefault("account_status", User.STATUS_ACTIVE)
        role, _ = UserRole.objects.get_or_create(
            code=UserRole.SUPER_ADMIN,
            defaults={"name": "Super Admin", "description": "Full platform control"},
        )
        extra_fields.setdefault("role", role)
        return self.create_user(email, full_name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel, SoftDeleteModel):
    STATUS_ACTIVE = "ACTIVE"
    STATUS_INACTIVE = "INACTIVE"
    STATUS_SUSPENDED = "SUSPENDED"
    STATUS_PENDING = "PENDING_VERIFICATION"

    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
        (STATUS_SUSPENDED, "Suspended"),
        (STATUS_PENDING, "Pending Verification"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=20, blank=True, default="")
    role = models.ForeignKey(UserRole, on_delete=models.PROTECT, related_name="users", null=True, blank=True)
    account_status = models.CharField(max_length=25, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    is_email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email


class UserProfile(UUIDTimeStampedModel):
    EXP_STATUS_CHOICES = [("FRESHER", "Fresher / Student"), ("EXPERIENCED", "Experienced")]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    profile_picture = models.ImageField(upload_to="avatars/", null=True, blank=True)
    industry = models.ForeignKey("taxonomy.Industry", on_delete=models.SET_NULL, null=True, blank=True)
    career_field = models.ForeignKey("taxonomy.CareerField", on_delete=models.SET_NULL, null=True, blank=True)
    job_role = models.ForeignKey("taxonomy.JobRole", on_delete=models.SET_NULL, null=True, blank=True)
    experience_level = models.ForeignKey("taxonomy.ExperienceLevel", on_delete=models.SET_NULL, null=True, blank=True)
    preferred_language = models.ForeignKey("taxonomy.Language", on_delete=models.SET_NULL, null=True, blank=True)
    location = models.CharField(max_length=150, blank=True, default="")
    education = models.TextField(blank=True, default="")
    college_university = models.CharField(max_length=200, blank=True, default="")
    graduation_details = models.CharField(max_length=150, blank=True, default="")
    experience_status = models.CharField(max_length=20, choices=EXP_STATUS_CHOICES, default="FRESHER")
    programming_languages = models.JSONField(default=list, blank=True)
    frameworks = models.JSONField(default=list, blank=True)
    preferred_technologies = models.JSONField(default=list, blank=True)
    notification_preferences = models.JSONField(default=dict, blank=True)
    career_goals = models.TextField(blank=True, default="")
    bio = models.TextField(blank=True, default="")

    def __str__(self):
        return f"Profile({self.user.email})"
