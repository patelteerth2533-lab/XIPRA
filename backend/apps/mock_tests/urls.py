from django.urls import path
from .views import (
    AttemptDetailView,
    AttemptListView,
    AttemptResultView,
    MockTestListCreateView,
    SaveAttemptAnswerView,
    StartTestAttemptView,
    SubmitAttemptView,
)

urlpatterns = [
    path("", MockTestListCreateView.as_view(), name="mock-test-list-create"),
    path("<uuid:id>/attempts/", StartTestAttemptView.as_view(), name="mock-test-start"),
    path("attempts/", AttemptListView.as_view(), name="attempt-list"),
    path("attempts/<uuid:attempt_id>/", AttemptDetailView.as_view(), name="attempt-detail"),
    path("attempts/<uuid:attempt_id>/answer/", SaveAttemptAnswerView.as_view(), name="attempt-save-answer"),
    path("attempts/<uuid:attempt_id>/submit/", SubmitAttemptView.as_view(), name="attempt-submit"),
    path("attempts/<uuid:attempt_id>/result/", AttemptResultView.as_view(), name="attempt-result"),
]
