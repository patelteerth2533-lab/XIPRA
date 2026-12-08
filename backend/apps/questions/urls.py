from django.urls import path
from .views import (
    QuestionBookmarkToggleView,
    QuestionDetailView,
    QuestionGenerateView,
    QuestionGenerationListView,
    QuestionGenerationStatusView,
    QuestionListView,
    QuestionMarkReadView,
    QuestionMarkUnreadView,
    QuestionReportView,
)

urlpatterns = [
    path("", QuestionListView.as_view(), name="question-list"),
    path("generate/", QuestionGenerateView.as_view(), name="question-generate"),
    path("generate/requests/", QuestionGenerationListView.as_view(), name="question-generate-list"),
    path("generate/<uuid:id>/", QuestionGenerationStatusView.as_view(), name="question-generate-status"),
    path("<uuid:id>/", QuestionDetailView.as_view(), name="question-detail"),
    path("<uuid:id>/read/", QuestionMarkReadView.as_view(), name="question-mark-read"),
    path("<uuid:id>/unread/", QuestionMarkUnreadView.as_view(), name="question-mark-unread"),
    path("<uuid:id>/bookmark/", QuestionBookmarkToggleView.as_view(), name="question-bookmark"),
    path("<uuid:id>/report/", QuestionReportView.as_view(), name="question-report"),
]
