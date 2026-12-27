from rest_framework import serializers
from .models import VerificationResult


class VerificationResultSerializer(serializers.ModelSerializer):
    """Formats verification results for API response."""

    verdict_color  = serializers.ReadOnlyField()
    source_summary = serializers.ReadOnlyField()

    class Meta:
        model  = VerificationResult
        fields = [
            'id',
            'overall_verdict',
            'verdict_color',
            'combined_score',
            'sources_say_fake',
            'sources_say_real',
            'total_sources',
            'source_summary',
            'related_articles',
            'newsapi_result',
            'gnews_result',
            'wikipedia_result',
            'factcheck_result',
            'gemini_result',
            'verification_time_ms',
            'verified_at',
        ]
        read_only_fields = fields


class VerifyRequestSerializer(serializers.Serializer):
    """Validates incoming verification requests."""
    detection_id = serializers.IntegerField(
        required=False,
        help_text='ID of existing detection to verify'
    )
    text  = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=50000
    )
    title = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )
    url   = serializers.URLField(
        required=False,
        allow_blank=True
    )

    def validate(self, data):
        if not data.get('detection_id') and not data.get('text'):
            raise serializers.ValidationError(
                "Provide either 'detection_id' or 'text'"
            )
        return data