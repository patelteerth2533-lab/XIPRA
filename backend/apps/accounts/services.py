from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from apps.taxonomy.models import Language, Skill, UserSkill
from .models import User, UserProfile, UserRole

EMAIL_VERIFY_SALT = "xipra-email-verify"
PASSWORD_RESET_SALT = "xipra-password-reset"


def generate_signed_token(user: User, salt: str) -> str:
    return signing.dumps({"uid": str(user.id), "email": user.email}, salt=salt)


def verify_signed_token(token: str, salt: str, max_age_seconds: int = 86400) -> User | None:
    try:
        payload = signing.loads(token, salt=salt, max_age=max_age_seconds)
        return User.objects.filter(id=payload["uid"], email=payload["email"], deleted_at__isnull=True).first()
    except (signing.BadSignature, signing.SignatureExpired, KeyError):
        return None


def send_verification_email(user: User) -> str:
    token = generate_signed_token(user, EMAIL_VERIFY_SALT)
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={token}"
    send_mail(
        subject="Verify your AI Interview Preparation Platform email",
        message=f"Hello {user.full_name},\n\nVerify your email by opening: {verify_url}\n\nThis link expires in 24 hours.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return token


def send_password_reset_email(user: User) -> str:
    token = generate_signed_token(user, PASSWORD_RESET_SALT)
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
    send_mail(
        subject="Password Reset — AI Interview Preparation Platform",
        message=f"Hello {user.full_name},\n\nReset your password using: {reset_url}\n\nThis link expires in 1 hour.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return token


@transaction.atomic
def register_candidate(validated_data: dict) -> tuple[User, str]:
    normal_role, _ = UserRole.objects.get_or_create(
        code=UserRole.NORMAL_USER,
        defaults={"name": "Normal User", "description": "Standard registered candidate"},
    )
    user = User.objects.create_user(
        email=validated_data["email"],
        full_name=validated_data["full_name"],
        password=validated_data["password"],
        phone_number=validated_data.get("phone_number", ""),
        role=normal_role,
        account_status=User.STATUS_PENDING,
        is_email_verified=False,
    )
    default_lang = Language.objects.filter(is_default=True).first() or Language.objects.filter(code="en").first()
    UserProfile.objects.create(
        user=user,
        profile_picture=validated_data.get("profile_picture"),
        preferred_language=default_lang,
    )

    from apps.subscriptions.services import assign_default_free_subscription
    assign_default_free_subscription(user)

    from apps.admin_ops.services import log_activity
    log_activity(user=user, event_type="USER_REGISTERED", entity_type="User", entity_id=str(user.id))

    token = send_verification_email(user)
    return user, token


def update_user_skills(user: User, skill_names: list[dict]) -> None:
    """Replace manual skills while preserving resume-extracted ones if desired, or sync full manual list."""
    from django.utils.text import slugify

    kept_ids = []
    for item in skill_names:
        raw_name = (item.get("name") or "").strip()
        if not raw_name:
            continue
        slug = slugify(raw_name)[:110] or raw_name.lower().replace(" ", "-")[:110]
        skill, _ = Skill.objects.get_or_create(
            slug=slug,
            defaults={"name": raw_name[:100], "category": item.get("category", "TECHNICAL")},
        )
        user_skill, _ = UserSkill.objects.update_or_create(
            user=user,
            skill=skill,
            defaults={
                "proficiency": item.get("proficiency", "INTERMEDIATE"),
                "source": item.get("source", "MANUAL"),
            },
        )
        kept_ids.append(user_skill.id)
    UserSkill.objects.filter(user=user, source="MANUAL").exclude(id__in=kept_ids).delete()
