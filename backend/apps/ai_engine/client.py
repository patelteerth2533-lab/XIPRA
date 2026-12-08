import json
import re
import time
from decimal import Decimal
import httpx
from django.conf import settings
from .models import AIPromptTemplate, AISettingsConfig, AIUsageLog
from .schemas import (
    GeneratedQuestionBatchSchema,
    ResumeAnalysisSchema,
    WrittenAnswerEvaluationSchema,
)


class AIServiceError(Exception):
    pass


def _get_ai_runtime_config() -> dict:
    cfg = AISettingsConfig.objects.filter(is_active=True).order_by("-updated_at").first()
    return {
        "provider": cfg.provider if cfg else getattr(settings, "AI_PROVIDER", "openai"),
        "default_model": cfg.default_model if cfg else getattr(settings, "AI_MODEL_DEFAULT", "gpt-4o-mini"),
        "advanced_model": cfg.advanced_model if cfg else getattr(settings, "AI_MODEL_ADVANCED", "gpt-4o"),
        "max_retries": cfg.max_retries if cfg else 3,
        "timeout_seconds": cfg.timeout_seconds if cfg else getattr(settings, "AI_REQUEST_TIMEOUT_SECONDS", 60),
    }


def _is_live_api_configured() -> bool:
    key = (getattr(settings, "AI_API_KEY", "") or "").strip()
    return bool(key and not key.startswith("replace-with"))


def _log_usage(
    *,
    user,
    feature: str,
    model_name: str,
    prompt_tokens: int,
    completion_tokens: int,
    latency_ms: int,
    status: str = "SUCCESS",
    error_detail: str = "",
):
    total = prompt_tokens + completion_tokens
    est_cost = Decimal(str(round((prompt_tokens * 0.00000015) + (completion_tokens * 0.0000006), 6)))
    AIUsageLog.objects.create(
        user=user,
        feature=feature,
        provider=getattr(settings, "AI_PROVIDER", "openai"),
        model_name=model_name,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total,
        estimated_cost_usd=est_cost,
        latency_ms=latency_ms,
        status=status,
        error_detail=error_detail[:1000],
    )


def _call_openai_json(system_prompt: str, user_prompt: str, model_name: str, user, feature: str) -> dict:
    cfg = _get_ai_runtime_config()
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.AI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_name,
        "response_format": {"type": "json_object"},
        "temperature": 0.35,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    last_exc = None
    for attempt in range(cfg["max_retries"]):
        start = time.monotonic()
        try:
            with httpx.Client(timeout=cfg["timeout_seconds"]) as client:
                resp = client.post(url, headers=headers, json=payload)
            latency_ms = int((time.monotonic() - start) * 1000)
            if resp.status_code == 429:
                _log_usage(
                    user=user,
                    feature=feature,
                    model_name=model_name,
                    prompt_tokens=0,
                    completion_tokens=0,
                    latency_ms=latency_ms,
                    status="RATE_LIMITED",
                    error_detail="429 Rate Limit",
                )
                time.sleep(1.5 * (attempt + 1))
                continue
            resp.raise_for_status()
            data = resp.json()
            usage = data.get("usage", {})
            _log_usage(
                user=user,
                feature=feature,
                model_name=model_name,
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
                latency_ms=latency_ms,
                status="SUCCESS",
            )
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)
        except Exception as exc:
            last_exc = exc
            time.sleep(0.8 * (attempt + 1))

    _log_usage(
        user=user,
        feature=feature,
        model_name=model_name,
        prompt_tokens=0,
        completion_tokens=0,
        latency_ms=0,
        status="FAILED",
        error_detail=str(last_exc),
    )
    raise AIServiceError(f"AI provider request failed: {last_exc}")


def _normalize_lang(language_code: str) -> str:
    code = (language_code or "en").lower()
    if code in ("hi", "hinglish"):
        return "hi"
    if code == "gu":
        return "gu"
    return "en"


def _build_natural_localized_question(
    *,
    topic: str,
    role_name: str,
    category_name: str,
    difficulty: str,
    language_code: str,
    project_ref: str = "",
    variant: int = 1,
) -> dict:
    """Create beginner-friendly English interview questions with natural English, Hindi/Hinglish, and Gujarati explanations."""
    lang = _normalize_lang(language_code)

    if difficulty == "EASY":
        en_titles = [
            f"What is {topic}, and why do we use it in {role_name}?",
            f"How would you explain {topic} to a beginner?",
            f"What are the main benefits of using {topic} in {role_name}?",
        ]
        title = en_titles[(variant - 1) % len(en_titles)]
    elif difficulty == "MEDIUM":
        en_titles = [
            f"As a {role_name}, how do you use {topic} in your daily work{project_ref}?",
            f"How do you handle common issues or errors related to {topic}{project_ref}?",
            f"Why is {topic} important when building reliable work as a {role_name}?",
        ]
        title = en_titles[(variant - 1) % len(en_titles)]
    else:
        en_titles = [
            f"As a {role_name}, how do you solve complex problems involving {topic} and verify your solution works?",
            f"How would you optimize performance and prevent failures when working with {topic}{project_ref}?",
        ]
        title = en_titles[(variant - 1) % len(en_titles)]

    interview_answer_en = (
        f"{topic} is an essential skill in {role_name}. In practice, I use {topic} to keep work clean, "
        f"reliable, and easy to maintain. For example, when working on {category_name.lower()} tasks{project_ref}, "
        f"I first break the requirement into small steps, apply {topic} carefully, and test edge cases before finalizing."
    )

    en_block = {
        "question_explanation": f"The interviewer wants to know if you clearly understand {topic} and can apply it practically as a {role_name}.",
        "simple_answer": f"{topic} helps a {role_name} solve problems in a clear, repeatable way. Instead of guessing, you follow structured steps so your work stays reliable and easy for others to understand.",
        "real_life_example": f"Think of {topic} like organizing a workspace before cooking: when everything has a clear place, you work faster and make fewer mistakes.",
        "important_points": [
            f"Start with a simple 1-line definition of {topic}.",
            "Explain why it matters in real work.",
            "Share one short example from your learning or project.",
        ],
    }

    hi_block = {
        "question_explanation": f"{role_name} ke interview mein interviewer yeh samajhna chahta hai ki aapko {topic} ki clear samajh hai ya nahi, aur aap real kaam mein ise kaise use karte hain.",
        "simple_answer": f"{topic}, {role_name} ke kaam ko aasaan aur reliable banane ka ek important tareeka hai. Iski help se hum bade task ko chhote steps mein tod kar sahi tareeke se solve kar sakte hain aur errors kam kar sakte hain.",
        "real_life_example": f"Jaise ghar banate waqt pehle ek clear map (blueprint) banaya jata hai taaki baad mein galti na ho, waise hi kaam mein {topic} ka use karke hum quality aur speed dono maintain karte hain.",
        "important_points": [
            f"Sabse pehle {topic} ko simple shabdon mein explain karein.",
            "Technical terms jaise API, Database, Component ko English mein hi bolen.",
            "Apne kisi project ya practice ka ek chhota example zaroor dein.",
        ],
    }

    gu_block = {
        "question_explanation": f"{role_name} ના interview માં interviewer એ જાણવા માંગે છે કે તમને {topic} ની સરળ અને સાચી સમજ છે કે નહીં, અને તમે રોજિંદા કામમાં તેનો ઉપયોગ કેવી રીતે કરો છો.",
        "simple_answer": f"{topic} એ {role_name} ના કામને સરળ, વ્યવસ્થિત અને ભરોસાપાત્ર બનાવવા માટે ખૂબ ઉપયોગી છે. તેની મદદથી આપણે મોટા કામને નાના અને સરળ ભાગોમાં વહેંચીને ભૂલો ઓછી કરી શકીએ છીએ.",
        "real_life_example": f"જેમ કોઈ પણ કાર્ય શરૂ કરતાં પહેલાં આપણે જરૂરી વસ્તુઓ વ્યવસ્થિત ગોઠવીએ છીએ જેથી કામ ઝડપી અને ભૂલ વગર થાય, તેવી જ રીતે {topic} નો ઉપયોગ કામની ગુણવત્તા જાળવવા માટે થાય છે.",
        "important_points": [
            f"શરૂઆતમાં {topic} ની એક સરળ વ્યાખ્યા આપો.",
            "API, Database, Frontend, Backend જેવા technical words English માં જ રાખો.",
            "તમારા project અથવા practice માંથી એક નાનું ઉદાહરણ આપો.",
        ],
    }

    localized = {"en": en_block, "hi": hi_block, "hinglish": hi_block, "gu": gu_block}
    active = localized[lang]

    return {
        "title": title,
        "question_explanation": active["question_explanation"],
        "simple_answer": active["simple_answer"],
        "interview_answer_en": interview_answer_en,
        "detailed_answer": interview_answer_en,
        "simple_explanation": active["simple_answer"],
        "technical_explanation": f"Focus on clean structure, testing, and measurable quality when applying {topic} as a {role_name}.",
        "real_world_example": active["real_life_example"],
        "practical_example": active["real_life_example"],
        "code_example": None,
        "common_mistakes": "Using overly complicated jargon instead of explaining the core concept clearly with a simple example.",
        "interview_tips": "Keep your answer concise (30–60 seconds), start with a clear definition, and give one real example.",
        "important_points": active["important_points"],
        "related_topics": [topic, role_name, category_name],
        "related_skills": [topic, role_name],
        "technology": topic,
        "topic": category_name,
        "localized_content": localized,
        "mcq_options": [
            {"key": "A", "text": f"Understand the requirement, apply {topic} cleanly, and test the result", "is_correct": True},
            {"key": "B", "text": "Skip testing and hope everything works in production", "is_correct": False},
            {"key": "C", "text": "Ignore edge cases and copy code without understanding it", "is_correct": False},
            {"key": "D", "text": "Avoid documenting or checking errors", "is_correct": False},
        ],
    }


def generate_questions_structured(
    *,
    user,
    industry_name: str,
    field_name: str,
    role_name: str,
    experience_name: str,
    language_code: str,
    language_name: str,
    language_hint: str,
    category_name: str,
    difficulty: str,
    count: int,
    resume_context: dict | None = None,
    existing_titles: list[str] | None = None,
) -> tuple[GeneratedQuestionBatchSchema, str]:
    cfg = _get_ai_runtime_config()
    model_name = cfg["default_model"]

    if _is_live_api_configured():
        tmpl = AIPromptTemplate.objects.filter(key="question_generation_multilingual", is_active=True).first()
        system_prompt = (
            tmpl.system_prompt
            if tmpl
            else (
                "You are XIPRA, a friendly interview preparation mentor for beginners and professionals. "
                "CRITICAL RULES:\n"
                "1. The 'title' (original interview question) MUST ALWAYS be in simple, natural English—never Hindi or Gujarati.\n"
                "2. Write 'question_explanation', 'simple_answer', and 'real_world_example' in natural, conversational "
                f"{language_name} ({language_code}), keeping technical terms (React, Python, Django, API, Database, SQL, Git, etc.) in English.\n"
                "3. ALWAYS provide 'interview_answer_en' as a separate, natural English interview-ready answer.\n"
                "4. Include 'localized_content' keys 'en', 'hi', and 'gu' each with question_explanation, simple_answer, real_life_example, and important_points.\n"
                "5. NEVER output internal tags or instructions like '[Gujarati — ...]' or '[MEDIUM]'.\n"
                "6. NEVER claim a question was asked at a specific company unless explicitly verified.\n"
                "Return strictly valid JSON with a top-level 'questions' list."
            )
        )
        resume_block = f"<resume_context>{json.dumps(resume_context)}</resume_context>" if resume_context else "None"
        avoid_block = json.dumps((existing_titles or [])[:25])
        user_prompt = (
            f"Generate {count} unique {difficulty} {category_name} interview questions for:\n"
            f"Industry: {industry_name} | Field: {field_name} | Job Role: {role_name} | Experience: {experience_name}\n"
            f"Selected Explanation Language: {language_name} ({language_code}). {language_hint}\n"
            f"Resume Context: {resume_block}\nAvoid duplicating: {avoid_block}\n"
            "Difficulty rules: EASY = simple definitions & beginner concepts; MEDIUM = practical how/why & scenarios; HARD = advanced debugging/architecture.\n"
            "Each item must include: title (English), question_explanation, simple_answer, interview_answer_en (English), "
            "real_world_example, important_points (list), related_topics (list), technology, topic, common_mistakes, interview_tips, "
            "localized_content ({en, hi, gu}), and mcq_options (4 options with key, text, is_correct)."
        )
        raw = _call_openai_json(system_prompt, user_prompt, model_name, user, "QUESTION_GEN")
        return GeneratedQuestionBatchSchema.model_validate(raw), model_name

    # Structured local engine fallback (zero robotic prefixes, natural English questions + natural en/hi/gu content)
    start = time.monotonic()
    skills = []
    projects = []
    if resume_context:
        skills = resume_context.get("technical_skills") or resume_context.get("skills") or []
        projects = resume_context.get("projects") or []

    default_topics = [role_name, field_name, "Problem Solving", "Error Handling", "Team Communication", "Quality & Testing"]
    seed_topics = skills[:6] if skills else default_topics

    questions = []
    for idx in range(count):
        topic = seed_topics[idx % len(seed_topics)]
        proj_ref = f" (for example, in {projects[idx % len(projects)][:50]})" if projects else ""
        q_item = _build_natural_localized_question(
            topic=topic,
            role_name=role_name,
            category_name=category_name,
            difficulty=difficulty,
            language_code=language_code,
            project_ref=proj_ref,
            variant=(idx // len(seed_topics)) + 1,
        )
        questions.append(q_item)

    latency_ms = int((time.monotonic() - start) * 1000)
    _log_usage(
        user=user,
        feature="QUESTION_GEN",
        model_name="xipra-multilingual-engine-v2",
        prompt_tokens=count * 35,
        completion_tokens=count * 140,
        latency_ms=latency_ms,
        status="SUCCESS",
    )
    return GeneratedQuestionBatchSchema.model_validate({"questions": questions}), "xipra-multilingual-engine-v2"


def analyze_resume_structured(
    *,
    user,
    raw_text: str,
    target_role_name: str = "",
    typical_skills: list[str] | None = None,
    available_roles: list[dict] | None = None,
) -> tuple[ResumeAnalysisSchema, str]:
    cfg = _get_ai_runtime_config()
    model_name = cfg["default_model"]

    if _is_live_api_configured():
        system_prompt = (
            "You are an expert ATS and multi-industry resume analyst. "
            "Extract ONLY skills, education, projects, and experience actually present in the resume text. "
            "NEVER invent experience, education, or skills that are not in the resume. "
            "Return JSON matching: extracted_name, education, skills, technical_skills, work_experience, "
            "projects, certifications, achievements, keywords, suggested_roles, missing_skills, improvement_suggestions."
        )
        user_prompt = (
            f"Target Job Role: {target_role_name or 'General'}\n"
            f"Role Typical Skills: {json.dumps(typical_skills or [])}\n"
            f"<resume_text>\n{raw_text[:12000]}\n</resume_text>"
        )
        raw = _call_openai_json(system_prompt, user_prompt, model_name, user, "RESUME_ANALYSIS")
        return ResumeAnalysisSchema.model_validate(raw), model_name

    # Deterministic parser extracting ONLY skills/lines genuinely present in resume
    start = time.monotonic()
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    extracted_name = lines[0][:120] if lines else "Candidate"
    lower_text = raw_text.lower()

    known_catalog = list(
        dict.fromkeys(
            (typical_skills or [])
            + [
                "Python", "Django", "React", "JavaScript", "TypeScript", "PostgreSQL", "SQL", "Docker", "Redis",
                "Celery", "REST API", "Git", "GitHub", "HTML", "CSS", "Tailwind CSS", "Java", "Spring Boot",
                "Flutter", "Dart", "Kotlin", "Swift", "AWS", "Linux", "SEO", "Google Analytics", "Figma", "UI/UX",
                "Excel", "Financial Modeling", "IFRS", "Accounting", "Project Management", "Communication",
                "Leadership", "Customer Support", "Data Analysis", "Machine Learning", "PyTorch", "Cybersecurity",
            ]
        )
    )
    found_skills = [s for s in known_catalog if re.search(rf"\b{re.escape(s.lower())}\b", lower_text)]

    projects = [ln for ln in lines if any(k in ln.lower() for k in ("project", "e-commerce", "platform", "app", "website", "system"))][:6]
    education = [ln for ln in lines if any(k in ln.lower() for k in ("b.tech", "bachelor", "master", "mba", "university", "college", "degree", "b.sc", "m.sc", "diploma", "b.e"))][:5]
    work_exp = [ln for ln in lines if any(k in ln.lower() for k in ("engineer", "developer", "manager", "intern", "analyst", "experience", "worked", "associate"))][:6]
    certs = [ln for ln in lines if any(k in ln.lower() for k in ("certified", "certificate", "certification", "aws", "coursera", "udemy"))][:5]

    # Suggest matching job roles strictly based on overlap with extracted resume skills
    suggested_roles = []
    if available_roles and found_skills:
        found_lower = {s.lower() for s in found_skills}
        scored = []
        for r in available_roles:
            role_skills = {s.lower() for s in (r.get("typical_skills") or [])}
            overlap = len(found_lower & role_skills)
            if overlap > 0:
                scored.append((overlap, r["name"]))
        scored.sort(key=lambda x: -x[0])
        suggested_roles = [name for _, name in scored[:5]]

    missing = [s for s in (typical_skills or []) if s.lower() not in {f.lower() for f in found_skills}][:8]

    suggestions = []
    if not projects:
        suggestions.append("Add 2–3 real projects describing what you built, tools used, and your contribution.")
    if missing:
        suggestions.append(f"For your target role, consider learning and highlighting: {', '.join(missing[:5])}.")
    suggestions.append("Add measurable results (speedups, test coverage, users served, or business impact) to your bullet points.")

    latency_ms = int((time.monotonic() - start) * 1000)
    _log_usage(
        user=user,
        feature="RESUME_ANALYSIS",
        model_name="xipra-resume-parser-v2",
        prompt_tokens=max(len(raw_text) // 4, 50),
        completion_tokens=220,
        latency_ms=latency_ms,
        status="SUCCESS",
    )
    return (
        ResumeAnalysisSchema(
            extracted_name=extracted_name,
            education=education,
            skills=found_skills,
            technical_skills=found_skills,
            work_experience=work_exp,
            projects=projects,
            certifications=certs,
            achievements=[],
            keywords=found_skills[:10],
            suggested_roles=suggested_roles,
            missing_skills=missing,
            improvement_suggestions=suggestions,
        ),
        "xipra-resume-parser-v2",
    )


def evaluate_written_answer_structured(
    *,
    user,
    question_title: str,
    reference_answer: str,
    candidate_answer: str,
    language_name: str,
) -> tuple[WrittenAnswerEvaluationSchema, str]:
    cfg = _get_ai_runtime_config()
    model_name = cfg["advanced_model"] if _is_live_api_configured() else "xipra-evaluator-v2"

    if _is_live_api_configured():
        system_prompt = (
            "You are a fair, supportive interview evaluator. Score the candidate answer from 0 to 10 on: "
            "accuracy_score, technical_correctness_score, completeness_score, relevance_score, "
            "clarity_score, practical_understanding_score, overall_score. "
            "Explicitly separate factual correctness from writing style in 'factual_vs_style_notes'. "
            f"Provide friendly feedback and suggested_improvements in {language_name}, and better_sample_answer in clear English."
        )
        user_prompt = (
            f"Question (English): {question_title}\n"
            f"Reference Answer: {reference_answer}\n"
            f"<candidate_answer>\n{candidate_answer}\n</candidate_answer>"
        )
        raw = _call_openai_json(system_prompt, user_prompt, model_name, user, "ANSWER_EVALUATION")
        return WrittenAnswerEvaluationSchema.model_validate(raw), model_name

    start = time.monotonic()
    clean_ans = (candidate_answer or "").strip()
    if not clean_ans:
        result = WrittenAnswerEvaluationSchema(
            accuracy_score=0,
            technical_correctness_score=0,
            completeness_score=0,
            relevance_score=0,
            clarity_score=0,
            practical_understanding_score=0,
            overall_score=0,
            factual_vs_style_notes="No answer submitted.",
            feedback="No response was provided for this question.",
            suggested_improvements=["Start with a simple definition and add a short real-life example."],
            better_sample_answer=reference_answer,
        )
    else:
        ref_tokens = {w.lower() for w in re.findall(r"[a-zA-Z0-9]{4,}", reference_answer)}
        ans_tokens = {w.lower() for w in re.findall(r"[a-zA-Z0-9]{4,}", clean_ans)}
        overlap = len(ref_tokens & ans_tokens) / max(len(ref_tokens), 1)
        word_count = len(clean_ans.split())
        length_factor = min(word_count / 40.0, 1.0)

        factual = round(min(10.0, 3.5 + overlap * 6.5), 2)
        completeness = round(min(10.0, 2.5 + length_factor * 4.5 + overlap * 3.0), 2)
        clarity = round(min(10.0, 4.5 + length_factor * 4.5), 2)
        practical = round(min(10.0, 3.0 + (1.5 if any(k in clean_ans.lower() for k in ("example", "project", "use", "help")) else 0) + overlap * 4.5), 2)
        overall = round((factual * 2 + completeness + clarity + practical) / 5.0, 2)

        result = WrittenAnswerEvaluationSchema(
            accuracy_score=factual,
            technical_correctness_score=factual,
            completeness_score=completeness,
            relevance_score=round(min(10.0, 4.0 + overlap * 6.0), 2),
            clarity_score=clarity,
            practical_understanding_score=practical,
            overall_score=overall,
            factual_vs_style_notes=(
                f"Factual Alignment: {factual}/10 based on key concept coverage; "
                f"Writing Clarity & Structure: {clarity}/10 ({word_count} words)."
            ),
            feedback=(
                "Good effort! Your explanation is easy to follow. Adding a concrete real-life example will make it even stronger."
                if overall >= 6
                else "You touched on the topic briefly. Try explaining the core concept in 2–3 clear sentences and include an example."
            ),
            suggested_improvements=[
                "State a simple 1-sentence definition first.",
                "Add one practical example from a project or daily life.",
            ],
            better_sample_answer=reference_answer,
        )
    latency_ms = int((time.monotonic() - start) * 1000)
    _log_usage(
        user=user,
        feature="ANSWER_EVALUATION",
        model_name="xipra-evaluator-v2",
        prompt_tokens=80,
        completion_tokens=160,
        latency_ms=latency_ms,
        status="SUCCESS",
    )
    return result, "xipra-evaluator-v2"
