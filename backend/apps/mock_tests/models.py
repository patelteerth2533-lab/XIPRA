from django.conf import settings
from django.db import models
from apps.core.models import SoftDeleteModel, UUIDTimeStampedModel


class MockTest(UUIDTimeStampedModel, SoftDeleteModel):
    TEST_TYPE_CHOICES = [("MCQ", "MCQ Mock Test"), ("WRITTEN", "Written Answer Mock Test")]
    DIFFICULTY_CHOICES = [
        ("EASY", "Easy"),
        ("MEDIUM", "Medium"),
        ("HARD", "Hard"),
        ("EXPERT", "Expert"),
        ("MIXED", "Mixed"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mock_tests")
    title = models.CharField(max_length=180)
    test_type = models.CharField(max_length=20, choices=TEST_TYPE_CHOICES)
    industry = models.ForeignKey("taxonomy.Industry", on_delete=models.PROTECT)
    job_role = models.ForeignKey("taxonomy.JobRole", on_delete=models.PROTECT)
    language = models.ForeignKey("taxonomy.Language", on_delete=models.PROTECT)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="MIXED")
    categories_json = models.JSONField(default=list, blank=True)
    question_count = models.PositiveIntegerField()
    duration_minutes = models.PositiveIntegerField(default=20)
    total_marks = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    is_resume_based = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]


class MockTestQuestion(UUIDTimeStampedModel):
    mock_test = models.ForeignKey(MockTest, on_delete=models.CASCADE, related_name="test_questions")
    question = models.ForeignKey("questions.Question", on_delete=models.PROTECT, related_name="mock_test_items")
    order_index = models.PositiveIntegerField()
    marks = models.DecimalField(max_digits=5, decimal_places=2, default=1)

    class Meta:
        ordering = ["order_index"]
        constraints = [
            models.UniqueConstraint(fields=["mock_test", "question"], name="uniq_mock_test_question"),
        ]


class TestAttempt(UUIDTimeStampedModel):
    STATUS_CHOICES = [
        ("IN_PROGRESS", "In Progress"),
        ("SUBMITTED", "Submitted"),
        ("EVALUATING", "Evaluating"),
        ("COMPLETED", "Completed"),
        ("EXPIRED", "Expired"),
    ]

    mock_test = models.ForeignKey(MockTest, on_delete=models.CASCADE, related_name="attempts")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="test_attempts")
    attempt_number = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="IN_PROGRESS", db_index=True)
    started_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    time_taken_seconds = models.PositiveIntegerField(default=0)
    is_auto_submitted = models.BooleanField(default=False)

    class Meta:
        ordering = ["-started_at"]
        indexes = [models.Index(fields=["user", "-started_at"])]


class UserTestAnswer(UUIDTimeStampedModel):
    attempt = models.ForeignKey(TestAttempt, on_delete=models.CASCADE, related_name="answers")
    mock_test_question = models.ForeignKey(MockTestQuestion, on_delete=models.CASCADE, related_name="user_answers")
    selected_options_json = models.JSONField(default=list, blank=True)
    written_answer = models.TextField(blank=True, default="")
    word_count = models.PositiveIntegerField(default=0)
    is_marked_for_review = models.BooleanField(default=False)
    time_spent_seconds = models.PositiveIntegerField(default=0)
    is_correct = models.BooleanField(null=True, blank=True)
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    answered_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["attempt", "mock_test_question"], name="uniq_attempt_question_answer"),
        ]


class TestResult(UUIDTimeStampedModel):
    attempt = models.OneToOneField(TestAttempt, on_delete=models.CASCADE, related_name="result")
    total_questions = models.PositiveIntegerField()
    correct_count = models.PositiveIntegerField(default=0)
    incorrect_count = models.PositiveIntegerField(default=0)
    unanswered_count = models.PositiveIntegerField(default=0)
    total_marks = models.DecimalField(max_digits=7, decimal_places=2)
    obtained_marks = models.DecimalField(max_digits=7, decimal_places=2)
    percentage = models.DecimalField(max_digits=5, decimal_places=2)
    avg_time_per_question_seconds = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    topic_breakdown_json = models.JSONField(default=list, blank=True)
    difficulty_breakdown_json = models.JSONField(default=list, blank=True)
    strong_topics_json = models.JSONField(default=list, blank=True)
    weak_topics_json = models.JSONField(default=list, blank=True)
    correction_note = models.TextField(blank=True, default="")
    calculated_at = models.DateTimeField(auto_now_add=True)


class AnswerEvaluation(UUIDTimeStampedModel):
    user_test_answer = models.ForeignKey(UserTestAnswer, on_delete=models.CASCADE, related_name="evaluations")
    version = models.PositiveIntegerField(default=1)
    accuracy_score = models.DecimalField(max_digits=4, decimal_places=2)
    technical_correctness_score = models.DecimalField(max_digits=4, decimal_places=2)
    completeness_score = models.DecimalField(max_digits=4, decimal_places=2)
    relevance_score = models.DecimalField(max_digits=4, decimal_places=2)
    clarity_score = models.DecimalField(max_digits=4, decimal_places=2)
    practical_understanding_score = models.DecimalField(max_digits=4, decimal_places=2)
    overall_score = models.DecimalField(max_digits=5, decimal_places=2)
    factual_vs_style_notes = models.TextField(blank=True, default="")
    feedback = models.TextField()
    suggested_improvements = models.JSONField(default=list, blank=True)
    better_sample_answer = models.TextField(blank=True, default="")
    ai_model_used = models.CharField(max_length=100, blank=True, default="")
    evaluated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version", "-evaluated_at"]
