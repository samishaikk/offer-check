from rest_framework import serializers
from .models import Scan, Signal
from detection.scoring import ADVICE

MAX_CONTENT_LENGTH = 5000

class ScanCreateSerializer(serializers.Serializer):
    input_type = serializers.ChoiceField(choices=Scan.InputType.choices)
    content = serializers.CharField(max_length=MAX_CONTENT_LENGTH)

    def validate(self, attrs):
        input_type = attrs["input_type"]
        content = attrs["content"]

        if input_type == Scan.InputType.URL:
            try:
                serializers.URLField().run_validation(content)
            except serializers.ValidationError:
                raise serializers.ValidationError(
                    {"content": "Enter a valid URL, e.g. https://example.com/job"}
                )

        if input_type == Scan.InputType.EMAIL and "@" not in content:
            raise serializers.ValidationError(
                {"content": "Paste the full email, including the From: line."}
            )
        return attrs


class SignalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Signal
        fields = ["code", "points", "evidence"]


class ScanDetailSerializer(serializers.ModelSerializer):
    signals = SignalSerializer(many=True, read_only=True)
    advice = serializers.SerializerMethodField()
    
    class Meta:
        model = Scan
        fields = [
            "id",
            "status",
            "input_type",
            "score",
            "verdict",
            "advice",
            "signals",
            "created_at",
            "completed_at",
        ]
        
    def get_advice(self, scan):
        return ADVICE.get(scan.verdict)