from django.db import transaction
from django.urls import reverse
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.views.generic import TemplateView
from .models import Scan
from .serializers import ScanCreateSerializer, ScanDetailSerializer
from .utils import hash_identifier
from .tasks import process_scan_task


class ScanCreateView(APIView):
    throttle_scope = "scans"
    
    def post(self, request):
        serializer = ScanCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        scan = Scan.objects.create(
            source=Scan.Source.WEB if request.headers.get("X-Client") == "web" else Scan.Source.API,
            input_type=serializer.validated_data["input_type"],
            raw_input=serializer.validated_data["content"],
            client_hash=hash_identifier(request.META.get("REMOTE_ADDR", "")),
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