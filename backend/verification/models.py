from django.db import models
from detection.models import DetectionResult


class VerificationResult(models.Model):
    """
    Stores the complete multi-source verification
    result for one detection.

    One DetectionResult can have ONE VerificationResult
    which contains results from ALL sources combined.
    """

    # Link to the original detection
    detection = models.OneToOneField(
        DetectionResult,
        on_delete=models.CASCADE,
        related_name='verification',
        help_text='The detection this verification belongs to'
    )

    # ── Overall Verdict ───────────────────────────────────────
    VERDICT_CHOICES = [
        ('CONFIRMED_FAKE',  'Confirmed Fake'),
        ('LIKELY_FAKE',     'Likely Fake'),
        ('UNVERIFIED',      'Unverified'),
        ('LIKELY_REAL',     'Likely Real'),
        ('CONFIRMED_REAL',  'Confirmed Real'),
    ]
    overall_verdict  = models.CharField(
        max_length=20,
        choices=VERDICT_CHOICES,
        default='UNVERIFIED'
    )

    # Final combined credibility score from all sources (0-100)
    combined_score   = models.IntegerField(default=50)

    # How many sources agree it's fake vs real
    sources_say_fake = models.IntegerField(default=0)
    sources_say_real = models.IntegerField(default=0)
    total_sources    = models.IntegerField(default=0)

    # ── Individual Source Results (stored as JSON) ─────────────
    # Each field stores the raw result from that source
    newsapi_result   = models.JSONField(null=True, blank=True)
    gnews_result     = models.JSONField(null=True, blank=True)
    wikipedia_result = models.JSONField(null=True, blank=True)
    factcheck_result = models.JSONField(null=True, blank=True)
    gemini_result    = models.JSONField(null=True, blank=True)

    # Related articles found during verification
    related_articles = models.JSONField(
        default=list,
        help_text='List of related real news articles found'
    )

    # ── Metadata ──────────────────────────────────────────────
    verified_at          = models.DateTimeField(auto_now_add=True)
    verification_time_ms = models.IntegerField(default=0)

    class Meta:
        ordering = ['-verified_at']

    def __str__(self):
        return f'Verification for Detection #{self.detection_id}: {self.overall_verdict}'

    @property
    def verdict_color(self):
        colors = {
            'CONFIRMED_FAKE': 'red',
            'LIKELY_FAKE':    'orange',
            'UNVERIFIED':     'yellow',
            'LIKELY_REAL':    'lightgreen',
            'CONFIRMED_REAL': 'green',
        }
        return colors.get(self.overall_verdict, 'gray')

    @property
    def source_summary(self):
        """
        Human readable summary like:
        "3 out of 4 sources indicate this is fake"
        """
        if self.total_sources == 0:
            return "No sources could verify this"
        return (
            f"{self.sources_say_fake} out of {self.total_sources} "
            f"sources indicate this may be fake"
        )