from django.contrib import admin
from django.utils import timezone
from .models import BlocklistEntry, Report


@admin.register(BlocklistEntry)
class BlocklistEntryAdmin(admin.ModelAdmin):
    list_display = ("entity", "status", "report_count", "updated_at")
    list_filter = ("status",)
    search_fields = ("entity__value",)
    actions = ["mark_confirmed", "mark_rejected"]

    @admin.action(description="Mark selected as confirmed scam")
    def mark_confirmed(self, request, queryset):
        queryset.update(status=BlocklistEntry.Status.CONFIRMED, reviewed_at=timezone.now())

    @admin.action(description="Mark selected as rejected")
    def mark_rejected(self, request, queryset):
        queryset.update(status=BlocklistEntry.Status.REJECTED, reviewed_at=timezone.now())


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("entity", "reason", "created_at")
    search_fields = ("entity__value",)