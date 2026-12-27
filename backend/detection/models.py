from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class DetectionResult(models.Model):
    """
    Stores every fake news detection result.

    Why save results?
    1. User can see their check history
    2. Analytics dashboard (trends over time)
    3. Cache - if same article checked again,
       return saved result instantly (no ML call needed)
    4. Community fact-checking reference
    """

    # ── Verdict Choices ───────────────────────────────────────
    VERDICT_CHOICES = [
        ('FAKE',      'Fake News'),
        ('REAL',      'Real News'),
        ('UNCERTAIN', 'Uncertain'),
    ]

    # ── Input Type ────────────────────────────────────────────
    INPUT_TYPE_CHOICES = [
        ('text',      'Plain Text'),
        ('url',       'Article URL'),
        ('whatsapp',  'WhatsApp Forward'),
        ('social',    'Social Media Post'),
    ]

    # ── Who checked it ────────────────────────────────────────
    # null=True means anonymous users can also check
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='detections',
        help_text='User who ran the check (null = anonymous)'
    )

    # ── Input Data ────────────────────────────────────────────
    input_type   = models.CharField(
        max_length=20,
        choices=INPUT_TYPE_CHOICES,
        default='text'
    )
    input_text   = models.TextField(
        help_text='The text that was analyzed'
    )
    input_title  = models.CharField(
        max_length=500,
        blank=True,
        help_text='Article title if available'
    )
    input_url    = models.URLField(
        max_length=2000,
        blank=True,
        null=True,
        help_text='Original URL if user submitted a URL'
    )
    input_source = models.CharField(
        max_length=200,
        blank=True,
        help_text='Domain name like bbc.com, cnn.com'
    )

    # ── ML Model Results ──────────────────────────────────────
    verdict = models.CharField(
        max_length=10,
        choices=VERDICT_CHOICES,
        help_text='Final verdict: FAKE, REAL, or UNCERTAIN'
    )
    confidence = models.FloatField(
        help_text='How confident the model is (0.0 to 1.0)'
    )
    fake_probability = models.FloatField(
        help_text='Probability the news is fake (0.0 to 1.0)'
    )
    real_probability = models.FloatField(
        help_text='Probability the news is real (0.0 to 1.0)'
    )
    credibility_score = models.IntegerField(
        help_text='Credibility score 0-100 (higher = more credible)'
    )
    processing_time_ms = models.IntegerField(
        default=0,
        help_text='How long the ML prediction took in milliseconds'
    )

    # ── Article Metadata (from scraping) ──────────────────────
    article_author      = models.CharField(max_length=200, blank=True)
    article_published   = models.DateTimeField(null=True, blank=True)
    article_image_url   = models.URLField(max_length=2000, blank=True)
    article_description = models.TextField(blank=True)
    # Add after existing fields
    language_detected   = models.CharField(max_length=5, default='en')
    sensationalism_score= models.FloatField(default=0.0)
    claims_extracted    = models.JSONField(default=list)
    named_entities      = models.JSONField(default=dict)
    fake_indicators     = models.JSONField(default=list)

    # ── Metadata ──────────────────────────────────────────────
    is_public  = models.BooleanField(
        default=False,
        help_text='If True, shown in community feed'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(
        null=True, blank=True,
        help_text='For rate limiting anonymous users'
    )

    class Meta:
        ordering = ['-created_at']  # Newest first
        indexes = [
            # These make database queries faster
            models.Index(fields=['verdict']),
            models.Index(fields=['created_at']),
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['input_url']),
        ]

    def __str__(self):
        title = self.input_title or self.input_text[:50]
        return f'[{self.verdict}] {title}'

    @property
    def is_fake(self):
        return self.verdict == 'FAKE'

    @property
    def verdict_color(self):
        colors = {
            'FAKE':      'red',
            'REAL':      'green',
            'UNCERTAIN': 'yellow'
        }
        return colors.get(self.verdict, 'gray')


class SavedArticle(models.Model):
    """
    Articles saved by users to their personal library.
    Like "bookmarks" for fact-checked articles.
    """
    user      = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='saved_articles'
    )
    detection = models.ForeignKey(
        DetectionResult,
        on_delete=models.CASCADE,
        related_name='saves'
    )
    note      = models.TextField(
        blank=True,
        help_text='Personal note added by user'
    )
    saved_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-saved_at']
        # Prevent saving same article twice
        unique_together = ['user', 'detection']

    def __str__(self):
        return f'{self.user.username} saved: {self.detection}'