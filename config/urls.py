from django.contrib import admin
from django.urls import include, path
from apps.checks.views import HomePageView

urlpatterns = [
    path("", HomePageView.as_view(), name="home"),
    path("admin/", admin.site.urls),
    path("api/", include("apps.checks.urls")),
    path("api/", include("apps.reports.urls")),
]