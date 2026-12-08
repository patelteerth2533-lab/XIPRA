from django.contrib import admin
from .models import BookmarkedQuestion, PreparationSession, QuestionReport, UserQuestionProgress


@admin.register(PreparationSession)
class PreparationSessionAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "job_role", "language", "total_questions", "created_at")


@admin.register(UserQuestionProgress)
class UserQuestionProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "question", "is_read", "read_count", "last_read_at")
    list_filter = ("is_read", "needs_revision")


@admin.register(BookmarkedQuestion)
class BookmarkedQuestionAdmin(admin.ModelAdmin):
    list_display = ("user", "question", "created_at")


@admin.register(QuestionReport)
class QuestionReportAdmin(admin.ModelAdmin):
    list_display = ("question", "user", "status", "created_at")
    list_filter = ("status",)
