from django.urls import path
from .views import ResumeDetailView, ResumeDownloadView, ResumeListView, ResumeReanalyzeView, ResumeUploadView

urlpatterns = [
    path("", ResumeListView.as_view(), name="resume-list"),
    path("upload/", ResumeUploadView.as_view(), name="resume-upload"),
    path("<uuid:id>/", ResumeDetailView.as_view(), name="resume-detail"),
    path("<uuid:id>/download/", ResumeDownloadView.as_view(), name="resume-download"),
    path("<uuid:id>/reanalyze/", ResumeReanalyzeView.as_view(), name="resume-reanalyze"),
]
