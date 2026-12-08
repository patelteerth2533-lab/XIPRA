from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminActivityLogListView,
    AdminAIPromptTemplateViewSet,
    AdminAISettingsViewSet,
    AdminAIUsageLogListView,
    AdminCareerFieldViewSet,
    AdminIndustryViewSet,
    AdminJobRoleViewSet,
    AdminManageUserSubscriptionView,
    AdminModerateQuestionView,
    AdminOverviewView,
    AdminPlanViewSet,
    AdminQuestionViewSet,
    AdminReportsView,
    AdminScanDuplicateQuestionsView,
    AdminSystemSettingViewSet,
    AdminUserDetailView,
    AdminUserListView,
    AdminUserRoleUpdateView,
    AdminUserStatusUpdateView,
)

router = DefaultRouter()
router.register("industries", AdminIndustryViewSet, basename="admin-industries")
router.register("fields", AdminCareerFieldViewSet, basename="admin-fields")
router.register("roles", AdminJobRoleViewSet, basename="admin-roles")
router.register("questions", AdminQuestionViewSet, basename="admin-questions")
router.register("plans", AdminPlanViewSet, basename="admin-plans")
router.register("settings", AdminSystemSettingViewSet, basename="admin-settings")
router.register("ai/prompts", AdminAIPromptTemplateViewSet, basename="admin-ai-prompts")
router.register("ai/settings", AdminAISettingsViewSet, basename="admin-ai-settings")

urlpatterns = [
    path("overview/", AdminOverviewView.as_view(), name="admin-overview"),
    path("users/", AdminUserListView.as_view(), name="admin-users"),
    path("users/<uuid:user_id>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("users/<uuid:user_id>/status/", AdminUserStatusUpdateView.as_view(), name="admin-user-status"),
    path("users/<uuid:user_id>/role/", AdminUserRoleUpdateView.as_view(), name="admin-user-role"),
    path("questions/scan-duplicates/", AdminScanDuplicateQuestionsView.as_view(), name="admin-scan-duplicates"),
    path("questions/<uuid:question_id>/moderate/", AdminModerateQuestionView.as_view(), name="admin-question-moderate"),
    path("subscriptions/<uuid:user_id>/manage/", AdminManageUserSubscriptionView.as_view(), name="admin-subscription-manage"),
    path("analytics/reports/", AdminReportsView.as_view(), name="admin-reports"),
    path("logs/activity/", AdminActivityLogListView.as_view(), name="admin-activity-logs"),
    path("logs/ai-usage/", AdminAIUsageLogListView.as_view(), name="admin-ai-logs"),
    path("", include(router.urls)),
]
