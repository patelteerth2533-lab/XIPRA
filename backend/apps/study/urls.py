from django.urls import path
from .views import BookmarkListView, PreparationSessionListView, ReadingHistoryListView

urlpatterns = [
    path("sessions/", PreparationSessionListView.as_view(), name="study-sessions"),
    path("history/", ReadingHistoryListView.as_view(), name="study-history"),
    path("bookmarks/", BookmarkListView.as_view(), name="study-bookmarks"),
]
