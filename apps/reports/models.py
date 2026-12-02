from django.db import models
from apps.checks.models import Entity
class BlocklistEntry(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        CONFIRMED = "confirmed", "Confirmed scam"
        REJECTED = "rejected", "Rejected"

    entity = models.OneToOneField(Entity, on_delete=models.CASCADE, related_name="blocklist_entry")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    report_count = models.PositiveIntegerField(default=0)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "blocklist entries"

    def __str__(self):
        return f"{self.entity} [{self.status}, {self.report_count} reports]"


class Report(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="reports")
    reporter_hash = models.CharField(max_length=64) 
    reason = models.CharField(max_length=300, blank=True)
    scan = models.ForeignKey(
        "checks.Scan",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reports",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["entity", "reporter_hash"], name="one_report_per_reporter"),
        ]

    def __str__(self):
        return f"report on {self.entity}"