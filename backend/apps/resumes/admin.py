from django.contrib import admin
from .models import Resume, ResumeAnalysis


class ResumeAnalysisInline(admin.StackedInline):
    model = ResumeAnalysis
    extra = 0


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "user", "file_type", "extraction_status", "is_active", "created_at")
    list_filter = ("file_type", "extraction_status", "is_active")
    search_fields = ("original_filename", "user__email")
    inlines = [ResumeAnalysisInline]
