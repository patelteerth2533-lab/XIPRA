from django.contrib import admin
from .models import CareerField, ExperienceLevel, Industry, JobRole, Language, Skill, UserSkill


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "display_order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")


@admin.register(CareerField)
class CareerFieldAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "is_active")
    list_filter = ("industry", "is_active")
    search_fields = ("name",)


@admin.register(JobRole)
class JobRoleAdmin(admin.ModelAdmin):
    list_display = ("name", "career_field", "is_active")
    list_filter = ("is_active", "career_field__industry")
    search_fields = ("name",)


@admin.register(ExperienceLevel)
class ExperienceLevelAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "min_years", "max_years", "display_order", "is_active")


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "native_name", "is_default", "is_active")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "slug")
    list_filter = ("category",)
    search_fields = ("name",)


@admin.register(UserSkill)
class UserSkillAdmin(admin.ModelAdmin):
    list_display = ("user", "skill", "proficiency", "source")
    list_filter = ("proficiency", "source")
