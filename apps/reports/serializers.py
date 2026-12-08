from rest_framework import serializers
from apps.checks.models import Entity
from detection.extractors import normalize_entity

REPORTABLE_KINDS = [Entity.Kind.UPI, Entity.Kind.PHONE, Entity.Kind.EMAIL, Entity.Kind.DOMAIN]

class ReportCreateSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=REPORTABLE_KINDS)
    value = serializers.CharField(max_length=255)
    reason = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        normalized = normalize_entity(attrs["kind"], attrs["value"])
        if normalized is None:
            raise serializers.ValidationError({"value": f"That doesn't look like a valid {attrs['kind']}."})
        attrs["value"] = normalized
        return attrs