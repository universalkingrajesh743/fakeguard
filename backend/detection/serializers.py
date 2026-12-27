from rest_framework import serializers
from .models import DetectionResult, SavedArticle


class DetectionRequestSerializer(serializers.Serializer):
    """
    Validates data coming IN from the user.

    User sends:
    {
        "text": "Some news article...",   ← either text OR url
        "url": "https://...",
        "title": "Optional headline",
        "is_public": false
    }
    """

    # At least one of text or url must be provided
    text = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=50000,
        help_text='News article text to analyze'
    )
    url = serializers.URLField(
        required=False,
        allow_blank=True,
        help_text='News article URL to analyze'
    )
    title = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Article headline (optional)'
    )
    is_public = serializers.BooleanField(
        default=False,
        help_text='Show result in community feed'
    )

    def validate(self, data):
        """
        Custom validation:
        Make sure user provided either text OR url (not neither)
        """
        text = data.get('text', '').strip()
        url  = data.get('url', '').strip()

        if not text and not url:
            raise serializers.ValidationError(
                "Please provide either 'text' or 'url' to analyze."
            )

        # If text provided, check minimum length
        if text and len(text.split()) < 5:
            raise serializers.ValidationError(
                "Text is too short. Please provide at least 5 words."
            )

        return data


class DetectionResultSerializer(serializers.ModelSerializer):
    """
    Formats detection results going OUT to the user.

    Returns:
    {
        "id": 42,
        "verdict": "FAKE",
        "confidence": 0.89,
        "credibility_score": 11,
        "verdict_color": "red",
        "input_title": "...",
        ...
    }
    """

    # Add computed properties from the model
    verdict_color = serializers.ReadOnlyField()
    is_fake       = serializers.ReadOnlyField()

    class Meta:
        model  = DetectionResult
        fields = [
            'id',
            'verdict',
            'confidence',
            'fake_probability',
            'real_probability',
            'credibility_score',
            'verdict_color',
            'is_fake',
            'input_title',
            'input_url',
            'input_source',
            'input_type',
            'article_author',
            'article_published',
            'article_image_url',
            'article_description',
            'processing_time_ms',
            'is_public',
            'created_at',
        ]
        read_only_fields = fields  # All fields are read-only in response


class DetectionHistorySerializer(serializers.ModelSerializer):
    """
    Shorter version for listing check history.
    Used in user dashboard - doesn't need all fields.
    """
    verdict_color = serializers.ReadOnlyField()

    class Meta:
        model  = DetectionResult
        fields = [
            'id',
            'verdict',
            'confidence',
            'credibility_score',
            'verdict_color',
            'input_title',
            'input_url',
            'input_type',
            'created_at',
        ]


class SavedArticleSerializer(serializers.ModelSerializer):
    """For user's saved/bookmarked articles."""
    detection = DetectionHistorySerializer(read_only=True)

    class Meta:
        model  = SavedArticle
        fields = ['id', 'detection', 'note', 'saved_at']