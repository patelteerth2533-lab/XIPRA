from django.contrib import admin
from .models import AIPromptTemplate, AISettingsConfig, AIUsageLog


@admin.register(AIPromptTemplate)
class AIPromptTemplateAdmin(admin.ModelAdmin):
    list_display = ("key", "name", "feature", "model_name", "temperature", "is_active", "updated_at")
    list_filter = ("feature", "is_active")
    search_fields = ("key", "name")


@admin.register(AISettingsConfig)
class AISettingsConfigAdmin(admin.ModelAdmin):
    list_display = ("provider", "default_model", "advanced_model", "max_retries", "daily_cost_cap_usd", "is_active", "updated_at")


@admin.register(AIUsageLog)
class AIUsageLogAdmin(admin.ModelAdmin):
    list_display = ("feature", "user", "provider", "model_name", "total_tokens", "estimated_cost_usd", "status", "created_at")
    list_filter = ("feature", "status", "model_name")
    search_fields = ("user__email", "error_detail")
