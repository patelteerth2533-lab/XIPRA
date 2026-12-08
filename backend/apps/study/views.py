from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from .models import BookmarkedQuestion, PreparationSession, UserQuestionProgress
from .serializers import BookmarkedQuestionSerializer, PreparationSessionSerializer, ReadingHistorySerializer


class PreparationSessionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PreparationSessionSerializer

    def get_queryset(self):
        return PreparationSession.objects.filter(user=self.request.user).select_related("industry", "job_role", "language")


class ReadingHistoryListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ReadingHistorySerializer

    def get_queryset(self):
        return (
            UserQuestionProgress.objects.filter(user=self.request.user, is_read=True)
            .select_related("question__category", "question__job_role")
            .order_by("-last_read_at")
        )


class BookmarkListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BookmarkedQuestionSerializer

    def get_queryset(self):
        return BookmarkedQuestion.objects.filter(user=self.request.user).select_related(
            "question__industry",
            "question__career_field",
            "question__job_role",
            "question__experience_level",
            "question__category",
            "question__language",
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["progress_map"] = {p.question_id: p for p in UserQuestionProgress.objects.filter(user=self.request.user)}
        ctx["bookmark_ids"] = set(BookmarkedQuestion.objects.filter(user=self.request.user).values_list("question_id", flat=True))
        return ctx
