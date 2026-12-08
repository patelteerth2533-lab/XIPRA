from django.contrib import admin
from .models import AnswerEvaluation, MockTest, MockTestQuestion, TestAttempt, TestResult, UserTestAnswer


@admin.register(MockTest)
class MockTestAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "test_type", "job_role", "difficulty", "question_count", "created_at")
    list_filter = ("test_type", "difficulty")
    search_fields = ("title", "user__email")


@admin.register(TestAttempt)
class TestAttemptAdmin(admin.ModelAdmin):
    list_display = ("mock_test", "user", "attempt_number", "status", "started_at", "submitted_at")
    list_filter = ("status",)
    search_fields = ("user__email", "mock_test__title")


@admin.register(TestResult)
class TestResultAdmin(admin.ModelAdmin):
    list_display = ("attempt", "obtained_marks", "total_marks", "percentage", "calculated_at")


admin.site.register(MockTestQuestion)
admin.site.register(UserTestAnswer)
admin.site.register(AnswerEvaluation)
