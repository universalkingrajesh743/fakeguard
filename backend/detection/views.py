import logging
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.core.cache import cache
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

from ml_models.model_loader import get_model_loader
from .models import DetectionResult, SavedArticle
from .serializers import (
    DetectionRequestSerializer,
    DetectionResultSerializer,
    DetectionHistorySerializer,
    SavedArticleSerializer,
)
from .scraper import ArticleScraper

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """
    Gets the real IP address of the user.
    Needed for rate limiting anonymous users.
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '0.0.0.0')


class DetectNewsView(APIView):
    """
    POST /api/v1/detect/analyze/

    Main detection endpoint. Accepts text or URL.

    Request body:
    {
        "text": "Some news article text...",
        "title": "Article headline",
        "is_public": false
    }

    OR:
    {
        "url": "https://news.example.com/article",
        "is_public": false
    }

    Response:
    {
        "verdict": "FAKE",
        "confidence": 0.89,
        "credibility_score": 11,
        ...
    }
    """

    # Allow both logged-in and anonymous users
    permission_classes = [AllowAny]

    def post(self, request):
        # Step 1: Validate incoming data
        serializer = DetectionRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    'error': 'Invalid input',
                    'details': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        validated = serializer.validated_data
        text      = validated.get('text', '').strip()
        url       = validated.get('url', '').strip()
        title     = validated.get('title', '').strip()
        is_public = validated.get('is_public', False)

        # Step 2: Check cache first
        # If same URL was checked recently, return saved result
        cache_key = None
        if url:
            cache_key = f"detection_url_{hash(url)}"
            cached = cache.get(cache_key)
            if cached:
                logger.info(f"Cache hit for URL: {url}")
                return Response(cached, status=status.HTTP_200_OK)

        # Step 3: Scrape URL if provided
        scraped = None
        input_type = 'text'
        article_author      = ''
        article_published   = None
        article_image_url   = ''
        article_description = ''
        source              = ''

        if url:
            input_type = 'url'
            logger.info(f"Scraping URL: {url}")

            scraper = ArticleScraper()
            scraped = scraper.scrape(url)

            if not scraped.success or not scraped.text:
                return Response(
                    {
                        'error': 'Could not extract content from this URL.',
                        'detail': scraped.error,
                        'suggestion': 'Please copy and paste the article text directly.'
                    },
                    status=status.HTTP_422_UNPROCESSABLE_ENTITY
                )

            # Use scraped data
            text                = scraped.text
            title               = title or scraped.title
            source              = scraped.source
            article_author      = scraped.author
            article_description = scraped.description
            article_image_url   = scraped.image_url

            if not article_published and scraped.success:
                article_published = None
                
        # Add NLP Analysis before ML prediction
        nlp_analysis = None
        try:
            from detection.nlp_analyzer import NLPAnalyzer
            from detection.multilingual import MultilingualDetector

            analyzer   = NLPAnalyzer()
            multilingual = MultilingualDetector()

            # Handle multilingual content
            lang_result = multilingual.process(text=text, title=title)

            # Use translated text for ML if non-English
            analysis_text = lang_result['translated_text']
            detected_lang = lang_result['original_language']

            # Run NLP analysis
            nlp_analysis = analyzer.analyze(text=analysis_text, title=title)

            logger.info(f"Language detected: {lang_result['language_name']}")
            logger.info(f"Sensationalism score: {nlp_analysis.sensationalism}")
            logger.info(f"Claims found: {len(nlp_analysis.claims)}")

        except Exception as e:
            logger.warning(f"NLP analysis failed (non-critical): {e}")
            analysis_text = text
            detected_lang = 'en'


        # Step 4: Run ML prediction
        try:
            logger.info(f"Running ML prediction on text ({len(text)} chars)")
            loader = get_model_loader()
            result = loader.predict(
                text=text,
                title=title if title else None,
                source=source if source else None,
            )

        except Exception as e:
            logger.error(f"ML prediction failed: {e}")
            return Response(
                {
                    'error': 'Detection service temporarily unavailable.',
                    'detail': str(e)
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        # Step 5: Save to database
        try:
            detection = DetectionResult.objects.create(
                user              = request.user if request.user.is_authenticated else None,
                input_type        = input_type,
                input_text        = text[:10000],  # Limit stored text size
                input_title       = title[:500] if title else '',
                input_url         = url if url else None,
                input_source      = source,
                verdict           = result.verdict,
                confidence        = result.confidence,
                fake_probability  = result.fake_probability,
                real_probability  = result.real_probability,
                credibility_score = result.credibility_score,
                processing_time_ms= result.processing_time_ms,
                article_author    = article_author,
                article_published = article_published,
                article_image_url = article_image_url[:2000] if article_image_url else '',
                article_description= article_description[:500] if article_description else '',
                is_public         = is_public,
                ip_address        = get_client_ip(request),
            )

            # Step 6: Cache URL results for 1 hour
            if cache_key:
                response_data = DetectionResultSerializer(detection).data
                cache.set(cache_key, response_data, 3600)

            # Step 7: Return result
            response_serializer = DetectionResultSerializer(detection)
            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            logger.error(f"Failed to save detection result: {e}")
            # Still return the ML result even if saving failed
            return Response(
                {
                    'verdict':            result.verdict,
                    'confidence':         result.confidence,
                    'fake_probability':   result.fake_probability,
                    'real_probability':   result.real_probability,
                    'credibility_score':  result.credibility_score,
                    'processing_time_ms': result.processing_time_ms,
                    'warning':            'Result could not be saved to history'
                },
                status=status.HTTP_200_OK
            )


class DetectionDetailView(generics.RetrieveAPIView):
    """
    GET /api/v1/detect/result/<id>/

    Get details of a specific detection result.
    """
    queryset            = DetectionResult.objects.all()
    serializer_class    = DetectionResultSerializer
    permission_classes  = [AllowAny]


class DetectionHistoryView(generics.ListAPIView):
    """
    GET /api/v1/detect/history/

    Returns logged-in user's check history.
    Requires authentication.
    """
    serializer_class   = DetectionHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Only return THIS user's results
        return DetectionResult.objects.filter(
            user=self.request.user
        ).order_by('-created_at')


class RecentDetectionsView(generics.ListAPIView):
    """
    GET /api/v1/detect/recent/

    Returns recent PUBLIC detection results.
    Used in community feed on homepage.
    """
    serializer_class   = DetectionResultSerializer
    permission_classes = [AllowAny]

    @method_decorator(cache_page(60))  # Cache for 60 seconds
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return DetectionResult.objects.filter(
            is_public=True
        ).order_by('-created_at')[:20]


class ModelStatusView(APIView):
    """
    GET /api/v1/detect/status/

    Check if ML model is loaded and ready.
    Useful for frontend to show loading state.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            loader = get_model_loader()
            return Response({
                'model_loaded': loader.is_ready,
                'status':       'ready' if loader.is_ready else 'loading',
                'device':       'gpu' if loader.is_ready else 'unknown',
            })
        except Exception as e:
            return Response({
                'model_loaded': False,
                'status':       'error',
                'error':        str(e),
            })
        
class ExplainDetectionView(APIView):
    """
    POST /api/v1/detect/explain/

    Returns word-level explanation for why
    the model said FAKE or REAL.

    Request:
    {
        "detection_id": 42
    }

    Response:
    {
        "fake_indicator_words": ["conspiracy", "SHOCKING"],
        "real_indicator_words": ["official", "according"],
        "word_scores": [...],
        "summary": "Words suggesting FAKE: conspiracy, SHOCKING..."
    }
    """
    permission_classes = [AllowAny]

    def post(self, request):
        detection_id = request.data.get('detection_id')

        if not detection_id:
            return Response(
                {'error': 'detection_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            detection = DetectionResult.objects.get(id=detection_id)
        except DetectionResult.DoesNotExist:
            return Response(
                {'error': 'Detection not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            from ml_models.predictor import FakeNewsPredictor
            from ml_models.explainer import FakeNewsExplainer
            from ml_models.model_loader import get_model_loader

            loader    = get_model_loader()
            explainer = FakeNewsExplainer(loader.predictor)

            explanation = explainer.explain(
                text=detection.input_text,
                title=detection.input_title,
                top_n=10,
            )

            return Response(explanation)

        except Exception as e:
            logger.error(f"Explanation failed: {e}")
            return Response(
                {'error': 'Explanation service unavailable'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )