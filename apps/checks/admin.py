from django.contrib import admin
from .models import Entity, KnownCompany, ModelVersion, Scan, Signal

class SignalInline(admin.TabularInline):
    model = Signal
    extra = 0


@admin.register(Scan)
class ScanAdmin(admin.ModelAdmin):
    list_display = ("id", "source", "input_type", "status", "score", "verdict", "created_at")
    list_filter = ("status", "verdict", "source")
    inlines = [SignalInline]


@admin.register(Entity)
class EntityAdmin(admin.ModelAdmin):
    list_display = ("kind", "value", "first_seen")
    list_filter = ("kind",)
    search_fields = ("value",)


@admin.register(KnownCompany)
class KnownCompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "official_domains")
    search_fields = ("name",)


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ("version", "is_active", "trained_at")
    list_filter = ("is_active",)