from django.contrib import admin
from .models import Question, QuestionAnswer, QuestionCategory, QuestionGenerationRequest


class QuestionAnswerInline(admin.StackedInline):
    model = QuestionAnswer
    extra = 0


@admin.register(QuestionCategory)
class QuestionCategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_active")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("title", "job_role", "technology", "difficulty", "review_status", "source_type", "report_count", "created_at")
    list_filter = ("difficulty", "review_status", "source_type", "category", "industry")
    search_fields = ("title", "technology", "topic", "company_tag")
    inlines = [QuestionAnswerInline]


@admin.register(QuestionGenerationRequest)
class QuestionGenerationRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "job_role", "language", "difficulty", "requested_count", "generated_count", "status", "created_at")
    list_filter = ("status", "difficulty", "language")
    search_fields = ("user__email", "job_role__name")
