import logging
from datetime import timedelta, date
from django.utils import timezone
from django.db.models import Count, Avg, Q
from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from detection.models import DetectionResult
from .models import TrendingTopic, DailyStats, SourceCredibility
from .serializers import (
    TrendingTopicSerializer,
    DailyStatsSerializer,
    SourceCredibilitySerializer,
)

logger = logging.getLogger(__name__)


class GlobalStatsView(APIView):
    """
    GET /api/v1/analytics/global/

    Returns site-wide statistics.
    Cached for 5 minutes for performance.

    Returns:
    {
        "total_checks":      1500,
        "total_fake":        600,
        "total_real":        700,
        "total_uncertain":   200,
        "fake_percentage":   40.0,
        "avg_credibility":   58.3,
        "checks_today":      45,
        "checks_this_week":  320,
    }
    """
    permission_classes = [AllowAny]

    def get(self, request):
        # Try cache first
        cached = cache.get('global_stats')
        if cached:
            return Response(cached)

        now   = timezone.now()
        today = now.date()
        week_ago = today - timedelta(days=7)

        # All detections
        all_detections = DetectionResult.objects.all()
        total          = all_detections.count()
        fake_count     = all_detections.filter(verdict='FAKE').count()
        real_count     = all_detections.filter(verdict='REAL').count()
        uncertain      = all_detections.filter(verdict='UNCERTAIN').count()

        # Today's checks
        checks_today = all_detections.filter(
            created_at__date=today
        ).count()

        # This week's checks
        checks_week = all_detections.filter(
            created_at__date__gte=week_ago
        ).count()

        # Average credibility score
        avg_cred = all_detections.aggregate(
            avg=Avg('credibility_score')
        )['avg'] or 50.0

        # Fake percentage
        fake_pct = round((fake_count / total * 100), 1) if total > 0 else 0

        stats = {
            'total_checks':     total,
            'total_fake':       fake_count,
            'total_real':       real_count,
            'total_uncertain':  uncertain,
            'fake_percentage':  fake_pct,
            'avg_credibility':  round(avg_cred, 1),
            'checks_today':     checks_today,
            'checks_this_week': checks_week,
        }

        # Cache for 5 minutes
        cache.set('global_stats', stats, 300)
        return Response(stats)


class DailyTrendView(APIView):
    """
    GET /api/v1/analytics/trends/daily/?days=30

    Returns daily detection counts for the last N days.
    Used for the line chart showing fake news trends over time.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        days = int(request.query_params.get('days', 30))
        days = min(days, 90)  # Max 90 days

        end_date   = timezone.now().date()
        start_date = end_date - timedelta(days=days)

        # Get real data from DetectionResult
        # Group by date and verdict
        results = (
            DetectionResult.objects
            .filter(created_at__date__gte=start_date)
            .extra(select={'day': "DATE(created_at)"})
            .values('day', 'verdict')
            .annotate(count=Count('id'))
            .order_by('day')
        )

        # Build date-keyed dict
        data_by_date = {}
        current = start_date
        while current <= end_date:
            data_by_date[str(current)] = {
                'date':      str(current),
                'total':     0,
                'fake':      0,
                'real':      0,
                'uncertain': 0,
            }
            current += timedelta(days=1)

        # Fill in actual data
        for r in results:
            day_str = str(r['day'])
            if day_str in data_by_date:
                data_by_date[day_str]['total'] += r['count']
                if r['verdict'] == 'FAKE':
                    data_by_date[day_str]['fake'] = r['count']
                elif r['verdict'] == 'REAL':
                    data_by_date[day_str]['real'] = r['count']
                elif r['verdict'] == 'UNCERTAIN':
                    data_by_date[day_str]['uncertain'] = r['count']

        return Response(list(data_by_date.values()))


class TrendingTopicsView(APIView):
    """
    GET /api/v1/analytics/trending/?limit=10

    Returns most common fake news topics/keywords.
    Built from article titles in detection history.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        limit = int(request.query_params.get('limit', 10))

        # Get from stored TrendingTopic model
        topics = TrendingTopic.objects.order_by('-fake_count')[:limit]

        if topics.exists():
            serializer = TrendingTopicSerializer(topics, many=True)
            return Response(serializer.data)

        # If no stored topics, generate from detection results
        topics_data = self._generate_from_detections(limit)
        return Response(topics_data)

    def _generate_from_detections(self, limit):
        """
        Extracts keywords from fake news article titles.
        Simple approach: split titles into words, count frequency.
        """
        import re
        from collections import Counter

        # Get recent fake detections with titles
        fake_detections = DetectionResult.objects.filter(
            verdict='FAKE'
        ).exclude(
            input_title=''
        ).values_list('input_title', flat=True)[:500]

        # Stop words to exclude
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on',
            'at', 'to', 'for', 'of', 'with', 'by', 'from', 'is',
            'are', 'was', 'were', 'be', 'been', 'has', 'have',
            'had', 'will', 'would', 'could', 'should', 'may',
            'might', 'this', 'that', 'it', 'its', 'not', 'no',
            'news', 'says', 'said', 'new', 'now', 'after',
        }

        # Extract words
        word_counter = Counter()
        for title in fake_detections:
            words = re.findall(r'\b[a-zA-Z]{4,}\b', title.lower())
            meaningful = [w for w in words if w not in stop_words]
            word_counter.update(meaningful)

        # Format as topic list
        topics = []
        for word, count in word_counter.most_common(limit):
            topics.append({
                'keyword':         word.title(),
                'fake_count':      count,
                'real_count':      0,
                'total_count':     count,
                'fake_percentage': 100.0,
            })

        return topics


class SourceStatsView(APIView):
    """
    GET /api/v1/analytics/sources/?limit=10

    Returns credibility stats for top news sources.
    Shows which domains produce most fake vs real news.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        limit = int(request.query_params.get('limit', 10))

        # Calculate from detection results
        sources = (
            DetectionResult.objects
            .exclude(input_source='')
            .values('input_source')
            .annotate(
                total=Count('id'),
                fake=Count('id', filter=Q(verdict='FAKE')),
                real=Count('id', filter=Q(verdict='REAL')),
                avg_cred=Avg('credibility_score'),
            )
            .filter(total__gte=1)
            .order_by('-total')[:limit]
        )

        result = []
        for s in sources:
            result.append({
                'domain':          s['input_source'],
                'total_checks':    s['total'],
                'fake_count':      s['fake'],
                'real_count':      s['real'],
                'avg_credibility': round(s['avg_cred'] or 50, 1),
                'reliability_label': (
                    'Reliable'   if (s['avg_cred'] or 50) >= 75 else
                    'Mixed'      if (s['avg_cred'] or 50) >= 50 else
                    'Unreliable'
                ),
            })

        return Response(result)


class VerdictDistributionView(APIView):
    """
    GET /api/v1/analytics/distribution/

    Returns pie chart data for verdict distribution.
    {
        "FAKE":      600,
        "REAL":      700,
        "UNCERTAIN": 200,
    }
    """
    permission_classes = [AllowAny]

    def get(self, request):
        distribution = (
            DetectionResult.objects
            .values('verdict')
            .annotate(count=Count('id'))
        )

        result = {'FAKE': 0, 'REAL': 0, 'UNCERTAIN': 0}
        for item in distribution:
            result[item['verdict']] = item['count']

        total = sum(result.values())
        return Response({
            'counts':       result,
            'total':        total,
            'percentages': {
                k: round(v / total * 100, 1) if total > 0 else 0
                for k, v in result.items()
            }
        })


class UserAnalyticsView(APIView):
    """
    GET /api/v1/analytics/user/

    Personal analytics for logged-in user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user       = request.user
        detections = DetectionResult.objects.filter(user=user)

        total    = detections.count()
        fake     = detections.filter(verdict='FAKE').count()
        real     = detections.filter(verdict='REAL').count()
        uncertain= detections.filter(verdict='UNCERTAIN').count()
        avg_cred = detections.aggregate(
            avg=Avg('credibility_score')
        )['avg'] or 50

        # Last 7 days activity
        week_ago   = timezone.now() - timedelta(days=7)
        recent     = detections.filter(created_at__gte=week_ago).count()

        # Most checked sources
        top_sources = (
            detections
            .exclude(input_source='')
            .values('input_source')
            .annotate(count=Count('id'))
            .order_by('-count')[:5]
        )

        return Response({
            'total_checks':     total,
            'fake_detected':    fake,
            'real_confirmed':   real,
            'uncertain':        uncertain,
            'avg_credibility':  round(avg_cred, 1),
            'checks_this_week': recent,
            'credibility_score':user.credibility_score,
            'credibility_level':user.credibility_level,
            'top_sources': [
                {'domain': s['input_source'], 'count': s['count']}
                for s in top_sources
            ],
        })