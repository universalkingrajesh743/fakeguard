from rest_framework import serializers
from .models import TrendingTopic, DailyStats, SourceCredibility


class TrendingTopicSerializer(serializers.ModelSerializer):
    fake_percentage = serializers.ReadOnlyField()

    class Meta:
        model  = TrendingTopic
        fields = [
            'id', 'keyword', 'fake_count',
            'real_count', 'total_count',
            'fake_percentage', 'last_updated',
        ]


class DailyStatsSerializer(serializers.ModelSerializer):
    fake_percentage = serializers.ReadOnlyField()

    class Meta:
        model  = DailyStats
        fields = [
            'date', 'total', 'fake_count',
            'real_count', 'uncertain', 'fake_percentage',
        ]


class SourceCredibilitySerializer(serializers.ModelSerializer):
    reliability_label = serializers.ReadOnlyField()

    class Meta:
        model  = SourceCredibility
        fields = [
            'domain', 'total_checks', 'fake_count',
            'real_count', 'avg_credibility', 'reliability_label',
        ]