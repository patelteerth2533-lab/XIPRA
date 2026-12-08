from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .services import get_candidate_dashboard_summary, get_candidate_performance_analytics


class CandidateDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(get_candidate_dashboard_summary(request.user))


class CandidatePerformanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(get_candidate_performance_analytics(request.user))
