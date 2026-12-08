import hashlib
import io
from django.conf import settings
from django.utils import timezone
from django.utils.text import slugify
from docx import Document
from pypdf import PdfReader
from apps.admin_ops.services import log_activity
from apps.ai_engine.client import analyze_resume_structured
from apps.core.exceptions import InvalidFileError
from apps.taxonomy.models import JobRole, Skill, UserSkill
from .models import Resume, ResumeAnalysis


def validate_and_read_resume_file(uploaded_file) -> tuple[str, str, bytes]:
    filename = uploaded_file.name or "resume"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ("pdf", "docx"):
        raise InvalidFileError("Only PDF and DOCX resume files are allowed.")

    if uploaded_file.size > settings.MAX_RESUME_SIZE_BYTES:
        raise InvalidFileError("Resume file exceeds the maximum allowed size (5 MB).")

    raw_bytes = uploaded_file.read()
    uploaded_file.seek(0)

    if ext == "pdf" and not raw_bytes.startswith(b"%PDF"):
        raise InvalidFileError("File content does not match a valid PDF document.")
    if ext == "docx" and not raw_bytes.startswith(b"PK"):
        raise InvalidFileError("File content does not match a valid DOCX archive.")

    sha256_hash = hashlib.sha256(raw_bytes).hexdigest()
    return ext.upper(), sha256_hash, raw_bytes


def extract_text_from_bytes(file_type: str, raw_bytes: bytes) -> str:
    stream = io.BytesIO(raw_bytes)
    if file_type == "PDF":
        reader = PdfReader(stream)
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if file_type == "DOCX":
        doc = Document(stream)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
        return "\n".join(parts).strip()
    return ""


def process_resume_analysis(resume_id: str) -> None:
    resume = Resume.objects.select_related("user__profile__job_role").filter(id=resume_id).first()
    if not resume:
        return

    analysis, _ = ResumeAnalysis.objects.get_or_create(resume=resume)
    try:
        resume.extraction_status = "PROCESSING"
        resume.save(update_fields=["extraction_status"])

        if not resume.raw_text:
            with resume.file.open("rb") as f:
                raw_bytes = f.read()
            resume.raw_text = extract_text_from_bytes(resume.file_type, raw_bytes)

        profile = getattr(resume.user, "profile", None)
        target_role = profile.job_role.name if profile and profile.job_role else ""
        typical_skills = profile.job_role.typical_skills if profile and profile.job_role else []
        available_roles = list(JobRole.objects.filter(is_active=True).values("name", "typical_skills"))

        parsed, model_name = analyze_resume_structured(
            user=resume.user,
            raw_text=resume.raw_text,
            target_role_name=target_role,
            typical_skills=typical_skills,
            available_roles=available_roles,
        )

        analysis.extracted_name = parsed.extracted_name[:150]
        analysis.education_json = parsed.education
        analysis.skills_json = parsed.skills
        analysis.technical_skills_json = parsed.technical_skills
        analysis.work_experience_json = parsed.work_experience
        analysis.projects_json = parsed.projects
        analysis.certifications_json = parsed.certifications
        analysis.achievements_json = parsed.achievements
        analysis.keywords_json = parsed.keywords
        analysis.suggested_roles_json = parsed.suggested_roles
        analysis.missing_skills_json = parsed.missing_skills
        analysis.improvement_suggestions_json = parsed.improvement_suggestions
        analysis.ai_model_used = model_name
        analysis.analyzed_at = timezone.now()
        analysis.status = "COMPLETED"
        analysis.error_message = ""
        analysis.save()

        resume.extraction_status = "COMPLETED"
        resume.save(update_fields=["raw_text", "extraction_status"])

        # Sync extracted skills into UserSkill
        for skill_name in (parsed.technical_skills or parsed.skills)[:20]:
            slug = slugify(skill_name)[:110] or skill_name.lower().replace(" ", "-")[:110]
            skill_obj, _ = Skill.objects.get_or_create(
                slug=slug,
                defaults={"name": skill_name[:100], "category": "TECHNICAL"},
            )
            UserSkill.objects.get_or_create(
                user=resume.user,
                skill=skill_obj,
                defaults={"proficiency": "INTERMEDIATE", "source": "RESUME_EXTRACTED"},
            )

        log_activity(
            user=resume.user,
            event_type="RESUME_ANALYZED",
            entity_type="Resume",
            entity_id=str(resume.id),
            metadata={"skills_count": len(parsed.skills)},
        )
    except Exception as exc:
        resume.extraction_status = "FAILED"
        resume.save(update_fields=["extraction_status"])
        analysis.status = "FAILED"
        analysis.error_message = str(exc)
        analysis.save(update_fields=["status", "error_message"])
