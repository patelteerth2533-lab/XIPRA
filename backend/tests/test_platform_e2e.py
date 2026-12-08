import io
from django.core.files.uploadedfile import SimpleUploadedFile
from docx import Document
from apps.accounts.models import User, UserRole
from apps.questions.models import Question, QuestionCategory
from apps.subscriptions.models import SubscriptionPlan
from apps.taxonomy.models import CareerField, ExperienceLevel, Industry, JobRole, Language


def _auth_headers(api_client, email: str, password: str) -> dict:
    resp = api_client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert resp.status_code == 200, resp.content
    return {"HTTP_AUTHORIZATION": f"Bearer {resp.data['access']}"}


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_registration_verification_login_and_full_profile(api_client, seeded_db, mailoutbox):
    reg_resp = api_client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Aarav Patel",
            "email": "aarav@example.com",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "phone_number": "+919876543210",
        },
        format="json",
    )
    assert reg_resp.status_code == 201
    assert len(mailoutbox) == 1
    token = mailoutbox[0].body.split("token=")[1].splitlines()[0].strip()

    # Blocked before verification
    login_unverified = api_client.post(
        "/api/v1/auth/login/",
        {"email": "aarav@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    assert login_unverified.status_code == 403

    verify_resp = api_client.post("/api/v1/auth/verify-email/", {"token": token}, format="json")
    assert verify_resp.status_code == 200

    headers = _auth_headers(api_client, "aarav@example.com", "StrongPassword123!")
    industry = Industry.objects.get(name="Software Development")
    field = CareerField.objects.filter(industry=industry).first()
    role = JobRole.objects.filter(career_field=field).first()
    lang = Language.objects.get(code="hi")
    exp = ExperienceLevel.objects.get(code="FRESHER")

    prof_resp = api_client.patch(
        "/api/v1/profile/",
        {
            "industry": str(industry.id),
            "career_field": str(field.id),
            "job_role": str(role.id),
            "preferred_language": lang.id,
            "experience_level": exp.id,
            "location": "Ahmedabad, India",
            "college_university": "GTU",
            "graduation_details": "2026 B.Tech",
            "experience_status": "FRESHER",
            "programming_languages": ["Python", "JavaScript"],
            "frameworks": ["Django", "React"],
            "education": "B.Tech Computer Science",
            "career_goals": "Backend Engineer",
        },
        format="json",
        **headers,
    )
    assert prof_resp.status_code == 200
    assert prof_resp.data["preferred_language_code"] == "hi"
    assert prof_resp.data["location"] == "Ahmedabad, India"
    assert "learning_stats" in prof_resp.data
    assert prof_resp.data["subscription"]["limits"]["daily_practice_limit"] == 300


def test_mandatory_three_language_question_rules(api_client, seeded_db):
    """Verify English original question + localized explanation/simple answer + separate English interview answer."""
    headers = _auth_headers(api_client, "candidate@xipra.local", "Candidate123!")
    react_q = Question.objects.get(title="What is React?")

    for lang_code, expected_exp_fragment in [
        ("en", "what React does"),
        ("hi", "React kya hai"),
        ("gu", "React શું છે"),
    ]:
        resp = api_client.get(f"/api/v1/questions/{react_q.id}/?lang={lang_code}", **headers)
        assert resp.status_code == 200
        data = resp.data
        assert data["title"] == "What is React?"
        ans = data["answer"]
        assert expected_exp_fragment in ans["question_explanation"]
        assert "React" in ans["simple_answer"]
        assert "JavaScript library" in ans["interview_answer_en"]
        serialized_blob = str(data)
        assert "[Gujarati" not in serialized_blob
        assert "[Hindi" not in serialized_blob
        assert "[MEDIUM]" not in serialized_blob

    # Also test AI-generated EASY beginner questions in Hindi
    industry = Industry.objects.get(name="Software Development")
    field = CareerField.objects.filter(industry=industry).first()
    role = JobRole.objects.filter(career_field=field, name="Frontend Developer").first()
    exp = ExperienceLevel.objects.get(code="FRESHER")
    lang_hi = Language.objects.get(code="hi")
    cat = QuestionCategory.objects.get(code="TECHNICAL")

    gen_resp = api_client.post(
        "/api/v1/questions/generate/",
        {
            "industry": str(industry.id),
            "career_field": str(field.id),
            "job_role": str(role.id),
            "experience_level": exp.id,
            "language": lang_hi.id,
            "category": cat.id,
            "difficulty": "EASY",
            "requested_count": 3,
        },
        format="json",
        **headers,
    )
    assert gen_resp.status_code == 202
    gen_list = api_client.get(f"/api/v1/questions/?generation_request={gen_resp.data['id']}", **headers)
    q_detail = api_client.get(f"/api/v1/questions/{gen_list.data['results'][0]['id']}/?lang=hi", **headers).data
    assert q_detail["title"].isascii()  # Original question in clean English
    assert "[Hindi" not in q_detail["answer"]["simple_answer"]
    assert q_detail["answer"]["interview_answer_en"]


def test_resume_upload_analysis_and_privacy_isolation(api_client, seeded_db):
    cand_headers = _auth_headers(api_client, "candidate@xipra.local", "Candidate123!")

    # Invalid file content rejected
    bad_file = SimpleUploadedFile("fake.pdf", b"NOT_A_PDF_HEADER", content_type="application/pdf")
    bad_resp = api_client.post("/api/v1/resumes/upload/", {"file": bad_file}, format="multipart", **cand_headers)
    assert bad_resp.status_code == 400

    docx_bytes = _make_docx_bytes(
        [
            "Riya Sharma",
            "B.Tech Computer Engineering",
            "Skills: Python, Django, React, PostgreSQL",
            "Project: Built an E-commerce Platform with Django and React",
            "Experience: Software Engineer Intern",
        ]
    )
    good_file = SimpleUploadedFile(
        "riya_resume.docx",
        docx_bytes,
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    up_resp = api_client.post("/api/v1/resumes/upload/", {"file": good_file}, format="multipart", **cand_headers)
    assert up_resp.status_code == 201
    resume_id = up_resp.data["id"]
    assert up_resp.data["extraction_status"] == "COMPLETED"
    assert "Python" in up_resp.data["analysis"]["technical_skills_json"]
    assert len(up_resp.data["analysis"]["suggested_roles_json"]) >= 1

    # Another user cannot access or download this resume
    other_role = UserRole.objects.get(code=UserRole.NORMAL_USER)
    User.objects.create_user(
        "other@example.com", "Other User", "OtherPass123!", role=other_role, account_status=User.STATUS_ACTIVE, is_email_verified=True
    )
    other_headers = _auth_headers(api_client, "other@example.com", "OtherPass123!")
    assert api_client.get(f"/api/v1/resumes/{resume_id}/", **other_headers).status_code == 403
    assert api_client.get(f"/api/v1/resumes/{resume_id}/download/", **other_headers).status_code == 403


def test_question_generation_quota_and_explicit_read_tracking(api_client, seeded_db):
    headers = _auth_headers(api_client, "candidate@xipra.local", "Candidate123!")
    industry = Industry.objects.get(name="Software Development")
    field = CareerField.objects.filter(industry=industry).first()
    role = JobRole.objects.filter(career_field=field, name="Backend Developer").first()
    exp = ExperienceLevel.objects.get(code="INTERMEDIATE")
    lang = Language.objects.get(code="hinglish")
    cat = QuestionCategory.objects.get(code="TECHNICAL")

    # Free plan allows max 50 per request -> 100 must be rejected with 429
    over_resp = api_client.post(
        "/api/v1/questions/generate/",
        {
            "industry": str(industry.id),
            "career_field": str(field.id),
            "job_role": str(role.id),
            "experience_level": exp.id,
            "language": lang.id,
            "category": cat.id,
            "difficulty": "MEDIUM",
            "requested_count": 100,
        },
        format="json",
        **headers,
    )
    assert over_resp.status_code == 429

    gen_resp = api_client.post(
        "/api/v1/questions/generate/",
        {
            "industry": str(industry.id),
            "career_field": str(field.id),
            "job_role": str(role.id),
            "experience_level": exp.id,
            "language": lang.id,
            "category": cat.id,
            "difficulty": "MEDIUM",
            "requested_count": 5,
        },
        format="json",
        **headers,
    )
    assert gen_resp.status_code == 202
    assert gen_resp.data["status"] == "COMPLETED"
    assert gen_resp.data["generated_count"] == 5

    # Listing questions does NOT mark them read
    list_resp = api_client.get(f"/api/v1/questions/?generation_request={gen_resp.data['id']}", **headers)
    assert list_resp.status_code == 200
    assert len(list_resp.data["results"]) == 5
    assert all(q["is_read"] is False for q in list_resp.data["results"])

    q_id = list_resp.data["results"][0]["id"]
    read_resp = api_client.post(f"/api/v1/questions/{q_id}/read/", {"time_spent_seconds": 45}, format="json", **headers)
    assert read_resp.status_code == 200
    assert read_resp.data["is_read"] is True

    hist_resp = api_client.get("/api/v1/study/history/", **headers)
    assert hist_resp.status_code == 200
    assert hist_resp.data["count"] == 1


def test_mcq_and_written_mock_tests_and_analytics(api_client, seeded_db):
    headers = _auth_headers(api_client, "candidate@xipra.local", "Candidate123!")
    industry = Industry.objects.get(name="Software Development")
    role = JobRole.objects.filter(name="Backend Developer").first()
    lang = Language.objects.get(code="en")

    # 1. Create and complete MCQ Mock Test
    mcq_create = api_client.post(
        "/api/v1/mock-tests/",
        {
            "title": "Backend MCQ Check",
            "test_type": "MCQ",
            "industry": str(industry.id),
            "job_role": str(role.id),
            "language": lang.id,
            "difficulty": "MEDIUM",
            "question_count": 3,
            "duration_minutes": 15,
        },
        format="json",
        **headers,
    )
    assert mcq_create.status_code == 201
    test_id = mcq_create.data["id"]

    start_resp = api_client.post(f"/api/v1/mock-tests/{test_id}/attempts/", {}, format="json", **headers)
    assert start_resp.status_code == 201
    attempt_id = start_resp.data["id"]

    detail = api_client.get(f"/api/v1/mock-tests/attempts/{attempt_id}/", **headers)
    assert detail.status_code == 200
    assert "is_correct" not in detail.data["questions"][0]["options"][0]

    for q_item in detail.data["questions"]:
        api_client.patch(
            f"/api/v1/mock-tests/attempts/{attempt_id}/answer/",
            {"mock_test_question_id": q_item["id"], "selected_options": ["A"]},
            format="json",
            **headers,
        )

    submit_resp = api_client.post(f"/api/v1/mock-tests/attempts/{attempt_id}/submit/", {}, format="json", **headers)
    assert submit_resp.status_code == 200
    assert submit_resp.data["status"] == "COMPLETED"
    assert float(submit_resp.data["result"]["percentage"]) == 100.0

    # Immutable after completion
    lock_resp = api_client.patch(
        f"/api/v1/mock-tests/attempts/{attempt_id}/answer/",
        {"mock_test_question_id": detail.data["questions"][0]["id"], "selected_options": ["B"]},
        format="json",
        **headers,
    )
    assert lock_resp.status_code == 400

    # 2. Written Mock Test with AI Evaluation
    wr_create = api_client.post(
        "/api/v1/mock-tests/",
        {
            "title": "Backend Written Check",
            "test_type": "WRITTEN",
            "industry": str(industry.id),
            "job_role": str(role.id),
            "language": lang.id,
            "difficulty": "MEDIUM",
            "question_count": 2,
            "duration_minutes": 20,
        },
        format="json",
        **headers,
    )
    assert wr_create.status_code == 201
    wr_attempt = api_client.post(f"/api/v1/mock-tests/{wr_create.data['id']}/attempts/", {}, format="json", **headers).data["id"]
    wr_detail = api_client.get(f"/api/v1/mock-tests/attempts/{wr_attempt}/", **headers).data
    for q_item in wr_detail["questions"]:
        api_client.patch(
            f"/api/v1/mock-tests/attempts/{wr_attempt}/answer/",
            {
                "mock_test_question_id": q_item["id"],
                "written_answer": "Use select_related and prefetch_related on Django querysets to avoid N+1 SQL queries and measure latency metrics.",
            },
            format="json",
            **headers,
        )
    wr_submit = api_client.post(f"/api/v1/mock-tests/attempts/{wr_attempt}/submit/", {}, format="json", **headers)
    assert wr_submit.status_code in (200, 202)
    wr_result = api_client.get(f"/api/v1/mock-tests/attempts/{wr_attempt}/result/", **headers)
    assert wr_result.status_code == 200
    assert wr_result.data["question_reviews"][0]["evaluation"] is not None

    # Candidate Analytics
    dash = api_client.get("/api/v1/analytics/dashboard/", **headers)
    assert dash.status_code == 200
    assert dash.data["kpis"]["total_mock_tests"] == 2


def test_admin_rbac_django_admin_and_subscription_security(api_client, seeded_db):
    cand_headers = _auth_headers(api_client, "candidate@xipra.local", "Candidate123!")
    assert api_client.get("/api/v1/admin/overview/", **cand_headers).status_code == 403
    assert api_client.get("/django-admin/").status_code == 302  # Redirects unauthenticated to django-admin login

    sa_headers = _auth_headers(api_client, "superadmin@xipra.local", "SuperAdmin123!")
    ov = api_client.get("/api/v1/admin/overview/", **sa_headers)
    assert ov.status_code == 200
    assert ov.data["users"]["total"] >= 2

    cand = User.objects.get(email="candidate@xipra.local")
    detail = api_client.get(f"/api/v1/admin/users/{cand.id}/", **sa_headers)
    assert detail.status_code == 200
    assert "learning" in detail.data

    # Candidate upgrade request creates PENDING payment (does not fake SUCCEEDED)
    prem = SubscriptionPlan.objects.get(code="PREMIUM_PRO")
    up_req = api_client.post("/api/v1/subscriptions/upgrade/", {"plan_id": str(prem.id), "billing_cycle": "MONTHLY"}, format="json", **cand_headers)
    assert up_req.status_code == 202
    assert up_req.data["payment"]["status"] == "PENDING"
    assert up_req.data["subscription"]["plan_code"] == "FREE"

    # Admin verified activation activates PREMIUM_PRO cleanly
    act_resp = api_client.post(
        f"/api/v1/admin/subscriptions/{cand.id}/manage/",
        {"action": "ACTIVATE", "plan_id": str(prem.id), "duration_days": 30, "payment_id": up_req.data["payment"]["id"]},
        format="json",
        **sa_headers,
    )
    assert act_resp.status_code == 200
    assert act_resp.data["subscription"]["plan_code"] == "PREMIUM_PRO"

    # Safe duplicate scan endpoint
    dup_resp = api_client.post("/api/v1/admin/questions/scan-duplicates/", {}, format="json", **sa_headers)
    assert dup_resp.status_code == 200
