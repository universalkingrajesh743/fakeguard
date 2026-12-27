from django.db import models


class TrendingTopic(models.Model):
    """
    Tracks trending fake news topics.
    Updated automatically when new detections come in.

    Example:
    - "COVID vaccines" → 150 fake articles detected
    - "Election fraud" → 89 fake articles detected
    """
    keyword       = models.CharField(max_length=100, unique=True)
    fake_count    = models.IntegerField(default=0)
    real_count    = models.IntegerField(default=0)
    total_count   = models.IntegerField(default=0)
    last_updated  = models.DateTimeField(auto_now=True)
    created_at    = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fake_count']

    def __str__(self):
        return f"{self.keyword} (fake: {self.fake_count})"

    @property
    def fake_percentage(self):
        if self.total_count == 0:
            return 0
        return round((self.fake_count / self.total_count) * 100, 1)


class DailyStats(models.Model):
    """
    Stores daily detection statistics.
    Used for the trend line chart on dashboard.

    One record per day showing:
    - How many articles were checked
    - How many were fake vs real
    """
    date        = models.DateField(unique=True)
    total       = models.IntegerField(default=0)
    fake_count  = models.IntegerField(default=0)
    real_count  = models.IntegerField(default=0)
    uncertain   = models.IntegerField(default=0)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.date}: {self.total} checks"

    @property
    def fake_percentage(self):
        if self.total == 0:
            return 0
        return round((self.fake_count / self.total) * 100, 1)


class SourceCredibility(models.Model):
    """
    Tracks credibility of news sources.
    Built automatically from detection results.

    Example:
    - bbc.com      → avg credibility 89/100
    - fakenews.com → avg credibility 12/100
    """
    domain           = models.CharField(max_length=200, unique=True)
    total_checks     = models.IntegerField(default=0)
    fake_count       = models.IntegerField(default=0)
    real_count       = models.IntegerField(default=0)
    avg_credibility  = models.FloatField(default=50.0)
    last_updated     = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-total_checks']

    def __str__(self):
        return f"{self.domain} ({self.avg_credibility:.0f}/100)"

    @property
    def reliability_label(self):
        if self.avg_credibility >= 75:
            return 'Reliable'
        elif self.avg_credibility >= 50:
            return 'Mixed'
        else:
            return 'Unreliable'