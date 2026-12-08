from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.auth_urls")),
    path("api/v1/profile/", include("apps.accounts.profile_urls")),
    path("api/v1/taxonomy/", include("apps.taxonomy.urls")),
    path("api/v1/resumes/", include("apps.resumes.urls")),
    path("api/v1/questions/", include("apps.questions.urls")),
    path("api/v1/study/", include("apps.study.urls")),
    path("api/v1/mock-tests/", include("apps.mock_tests.urls")),
    path("api/v1/subscriptions/", include("apps.subscriptions.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
    path("api/v1/admin/", include("apps.admin_ops.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
