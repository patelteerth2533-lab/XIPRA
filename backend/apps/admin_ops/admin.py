from django.contrib import admin
from .models import ActivityLog, SystemSetting


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("event_type", "user", "actor", "entity_type", "created_at")
    list_filter = ("event_type",)
    search_fields = ("user__email", "event_type")


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "is_public", "updated_at")
