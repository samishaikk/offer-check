from django.urls import path
from .views import ScanCreateView, ScanDetailView

urlpatterns = [
    path("scans/", ScanCreateView.as_view(), name="scan-create"),
    path("scans/<uuid:pk>/", ScanDetailView.as_view(), name="scan-detail"),
]