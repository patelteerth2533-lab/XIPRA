from django.db.models import Count, Q
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from apps.questions.models import QuestionCategory
from apps.questions.serializers import QuestionCategorySerializer
from .models import CareerField, ExperienceLevel, Industry, JobRole, Language, Skill
from .serializers import (
    CareerFieldSerializer,
    ExperienceLevelSerializer,
    IndustrySerializer,
    JobRoleSerializer,
    LanguageSerializer,
    SkillSerializer,
)


class IndustryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = IndustrySerializer
    pagination_class = None
    search_fields = ["name", "description"]

    def get_queryset(self):
        return (
            Industry.objects.filter(is_active=True)
            .annotate(field_count=Count("fields", filter=Q(fields__is_active=True, fields__deleted_at__isnull=True)))
            .order_by("display_order", "name")
        )


class IndustryFieldsListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CareerFieldSerializer
    pagination_class = None
    search_fields = ["name"]

    def get_queryset(self):
        return CareerField.objects.filter(
            industry_id=self.kwargs["industry_id"],
            is_active=True,
        ).select_related("industry")


class FieldRolesListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = JobRoleSerializer
    pagination_class = None
    search_fields = ["name"]

    def get_queryset(self):
        return JobRole.objects.filter(
            career_field_id=self.kwargs["field_id"],
            is_active=True,
        ).select_related("career_field")


class ExperienceLevelListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ExperienceLevelSerializer
    pagination_class = None
    queryset = ExperienceLevel.objects.filter(is_active=True)


class LanguageListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = LanguageSerializer
    pagination_class = None
    queryset = Language.objects.filter(is_active=True)


class QuestionCategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = QuestionCategorySerializer
    pagination_class = None
    queryset = QuestionCategory.objects.filter(is_active=True)


class SkillListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SkillSerializer
    search_fields = ["name"]
    queryset = Skill.objects.all()
