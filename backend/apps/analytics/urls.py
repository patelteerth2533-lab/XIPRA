from django.urls import path
from .views import CandidateDashboardView, CandidatePerformanceView

urlpatterns = [
    path("dashboard/", CandidateDashboardView.as_view(), name="analytics-dashboard"),
    path("performance/", CandidatePerformanceView.as_view(), name="analytics-performance"),
]
