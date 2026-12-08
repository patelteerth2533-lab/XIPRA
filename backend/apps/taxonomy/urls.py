from django.urls import path
from .views import (
    ExperienceLevelListView,
    FieldRolesListView,
    IndustryFieldsListView,
    IndustryListView,
    LanguageListView,
    QuestionCategoryListView,
    SkillListView,
)

urlpatterns = [
    path("industries/", IndustryListView.as_view(), name="taxonomy-industries"),
    path("industries/<uuid:industry_id>/fields/", IndustryFieldsListView.as_view(), name="taxonomy-industry-fields"),
    path("fields/<uuid:field_id>/roles/", FieldRolesListView.as_view(), name="taxonomy-field-roles"),
    path("experience-levels/", ExperienceLevelListView.as_view(), name="taxonomy-experience-levels"),
    path("languages/", LanguageListView.as_view(), name="taxonomy-languages"),
    path("categories/", QuestionCategoryListView.as_view(), name="taxonomy-categories"),
    path("skills/", SkillListView.as_view(), name="taxonomy-skills"),
]
