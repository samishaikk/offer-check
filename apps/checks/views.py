import logging

from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse

from django.db import transaction
from django.urls import reverse
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.views.generic import TemplateView
from apps.checks.utils import client_ip, hash_identifier
from .models import Scan
from .serializers import ScanCreateSerializer, ScanDetailSerializer
from .utils import hash_identifier
from .tasks import process_scan_task

logger = logging.getLogger(__name__)

class ScanCreateView(APIView):
    throttle_scope = "scans"
    
    def post(self, request):
        serializer = ScanCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        scan = Scan.objects.create(
            source=Scan.Source.WEB if request.headers.get("X-Client") == "web" else Scan.Source.API,
            input_type=serializer.validated_data["input_type"],
            raw_input=serializer.validated_data["content"],
            client_hash=hash_identifier(client_ip(request)),
        )
        transaction.on_commit(lambda: process_scan_task.delay(str(scan.id)))

        status_url = request.build_absolute_uri(reverse("scan-detail", args=[scan.id]))
        return Response(
            {"id": scan.id, "status": scan.status, "status_url": status_url},
            status=status.HTTP_202_ACCEPTED,
        )


class ScanDetailView(generics.RetrieveAPIView):
    serializer_class = ScanDetailSerializer
    queryset = Scan.objects.prefetch_related("signals")
    
class HomePageView(TemplateView):
    template_name = "checks/index.html"
    
def health(request):
    checks = {}

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        checks["database"] = "ok"
    except Exception:
        logger.exception("health check: database failed")
        checks["database"] = "error"

    try:
        cache.set("health-check", "ok", timeout=10)
        checks["cache"] = "ok" if cache.get("health-check") == "ok" else "error"
    except Exception:
        logger.exception("health check: cache failed")
        checks["cache"] = "error"

    healthy = all(value == "ok" for value in checks.values())
    return JsonResponse({"status": "ok" if healthy else "error", **checks}, status=200 if healthy else 503)