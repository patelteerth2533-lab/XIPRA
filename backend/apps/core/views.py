from django.core.cache import cache
from django.db import connection
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        db_ok = False
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                db_ok = True
        except Exception:
            db_ok = False

        cache_ok = False
        try:
            cache.set("healthcheck_ping", "ok", timeout=10)
            cache_ok = cache.get("healthcheck_ping") == "ok"
        except Exception:
            cache_ok = False

        return Response(
            {
                "status": "healthy" if (db_ok and cache_ok) else "degraded",
                "database": "ok" if db_ok else "error",
                "cache": "ok" if cache_ok else "error",
            }
        )
