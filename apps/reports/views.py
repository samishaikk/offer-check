from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.checks.utils import hash_identifier
from apps.checks.utils import client_ip, hash_identifier

from .serializers import ReportCreateSerializer
from .services import submit_report

class ReportCreateView(APIView):
    throttle_scope = "reports"

    def post(self, request):
        serializer = ReportCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        created, entry = submit_report(
            kind=data["kind"],
            value=data["value"],
            reason=data["reason"],
            reporter_hash=hash_identifier(client_ip(request)),
        )
        return Response(
            {"kind": data["kind"], "value": data["value"], "status": entry.status, "already_reported": not created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )