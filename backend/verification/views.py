import logging
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from detection.models import DetectionResult
from .models import VerificationResult
from .serializers import VerificationResultSerializer, VerifyRequestSerializer
from .aggregator import VerificationAggregator

logger = logging.getLogger(__name__)


class VerifyNewsView(APIView):
    """
    POST /api/v1/verify/check/

    Runs multi-source verification on an article.

    Request:
    {
        "detection_id": 42    ← verify an existing detection
    }
    OR
    {
        "text":  "Article text...",
        "title": "Article title"
    }
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        validated    = serializer.validated_data
        detection_id = validated.get('detection_id')
        text         = validated.get('text', '')
        title        = validated.get('title', '')

        # Get ML credibility score if detection_id provided
        ml_score    = 50
        detection   = None
        url         = ''

        if detection_id:
            try:
                detection = DetectionResult.objects.get(id=detection_id)
                text      = text or detection.input_text
                title     = title or detection.input_title
                url       = detection.input_url or ''
                ml_score  = detection.credibility_score

                # Return cached result if already verified
                if hasattr(detection, 'verification'):
                    logger.info(f"Returning cached verification for detection {detection_id}")
                    result_serializer = VerificationResultSerializer(
                        detection.verification
                    )
                    return Response(result_serializer.data)

            except DetectionResult.DoesNotExist:
                return Response(
                    {'error': f'Detection #{detection_id} not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

        if not text:
            return Response(
                {'error': 'No text to verify'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Run verification
        try:
            logger.info("Starting multi-source verification...")
            aggregator = VerificationAggregator()
            result     = aggregator.verify(
                text=text,
                title=title,
                url=url,
                ml_credibility_score=ml_score,
            )

            # Save to database if linked to detection
            if detection:
                verification = VerificationResult.objects.create(
                    detection        = detection,
                    overall_verdict  = result['overall_verdict'],
                    combined_score   = result['combined_score'],
                    sources_say_fake = result['sources_say_fake'],
                    sources_say_real = result['sources_say_real'],
                    total_sources    = result['total_sources'],
                    newsapi_result   = result['newsapi_result'],
                    gnews_result     = result['gnews_result'],
                    wikipedia_result = result['wikipedia_result'],
                    factcheck_result = result['factcheck_result'],
                    gemini_result    = result['gemini_result'],
                    related_articles = result['related_articles'],
                    verification_time_ms = result['verification_time_ms'],
                )
                result_serializer = VerificationResultSerializer(verification)
                return Response(result_serializer.data, status=status.HTTP_201_CREATED)

            # Return without saving if no detection linked
            return Response(result, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return Response(
                {'error': 'Verification service unavailable', 'detail': str(e)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )


class VerificationDetailView(generics.RetrieveAPIView):
    """
    GET /api/v1/verify/result/<detection_id>/
    Get verification result for a specific detection.
    """
    permission_classes = [AllowAny]

    def get(self, request, detection_id):
        try:
            detection    = DetectionResult.objects.get(id=detection_id)
            verification = detection.verification
            serializer   = VerificationResultSerializer(verification)
            return Response(serializer.data)
        except DetectionResult.DoesNotExist:
            return Response(
                {'error': 'Detection not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except VerificationResult.DoesNotExist:
            return Response(
                {'error': 'Not verified yet. Run POST /verify/check/ first'},
                status=status.HTTP_404_NOT_FOUND
            )