import logging
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserProfileSerializer,
    UpdateProfileSerializer,
    ChangePasswordSerializer,
)

User   = get_user_model()
logger = logging.getLogger(__name__)


def get_tokens_for_user(user):
    """
    Generates JWT tokens for a user.

    Returns both:
    - access token:  short-lived (2 hours) - used for API calls
    - refresh token: long-lived (7 days)  - used to get new access token
    """
    refresh = RefreshToken.for_user(user)
    return {
        'access':  str(refresh.access_token),
        'refresh': str(refresh),
    }


class RegisterView(APIView):
    """
    POST /api/v1/auth/register/

    Creates a new user account.

    Request:
    {
        "email":     "user@example.com",
        "username":  "john123",
        "password":  "securepass123",
        "password2": "securepass123",
        "full_name": "John Doe"
    }

    Response:
    {
        "message": "Account created successfully!",
        "user":    { ...profile data... },
        "tokens":  { "access": "...", "refresh": "..." }
    }
    """
    permission_classes = [AllowAny]  # Anyone can register

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    'error':   'Registration failed',
                    'details': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create the user
        user = serializer.save()
        logger.info(f"New user registered: {user.email}")

        # Generate JWT tokens immediately
        tokens = get_tokens_for_user(user)

        # Return user data + tokens
        return Response(
            {
                'message': 'Account created successfully!',
                'user':    UserProfileSerializer(user).data,
                'tokens':  tokens,
            },
            status=status.HTTP_201_CREATED
        )


class LoginView(APIView):
    """
    POST /api/v1/auth/login/

    Logs in an existing user.

    Request:
    {
        "email":    "user@example.com",
        "password": "securepass123"
    }

    Response:
    {
        "message": "Login successful!",
        "user":    { ...profile data... },
        "tokens":  { "access": "...", "refresh": "..." }
    }
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {'error': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        email    = serializer.validated_data['email'].lower()
        password = serializer.validated_data['password']

        # Find user by email
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'error': 'No account found with this email address.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Check password
        if not user.check_password(password):
            return Response(
                {'error': 'Incorrect password. Please try again.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Check account is active
        if not user.is_active:
            return Response(
                {'error': 'Your account has been disabled. Contact support.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Update last active timestamp
        user.last_active = timezone.now()
        user.save(update_fields=['last_active'])

        # Generate tokens
        tokens = get_tokens_for_user(user)

        logger.info(f"User logged in: {user.email}")

        return Response(
            {
                'message': 'Login successful!',
                'user':    UserProfileSerializer(user).data,
                'tokens':  tokens,
            },
            status=status.HTTP_200_OK
        )


class LogoutView(APIView):
    """
    POST /api/v1/auth/logout/

    Logs out user by blacklisting their refresh token.
    After this, the refresh token can no longer be used.

    Request:
    {
        "refresh": "the_refresh_token_here"
    }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            if not refresh_token:
                return Response(
                    {'error': 'Refresh token required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Blacklist the token
            token = RefreshToken(refresh_token)
            token.blacklist()

            return Response(
                {'message': 'Logged out successfully.'},
                status=status.HTTP_200_OK
            )
        except TokenError:
            return Response(
                {'error': 'Invalid or expired token'},
                status=status.HTTP_400_BAD_REQUEST
            )


class ProfileView(APIView):
    """
    GET  /api/v1/auth/profile/  → Get profile
    PUT  /api/v1/auth/profile/  → Update profile
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return current user's profile."""
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)

    def put(self, request):
        """Update current user's profile."""
        serializer = UpdateProfileSerializer(
            request.user,
            data=request.data,
            partial=True,  # Allow partial updates
            context={'request': request}
        )
        if not serializer.is_valid():
            return Response(
                {'error': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        serializer.save()
        return Response(
            {
                'message': 'Profile updated successfully!',
                'user':    UserProfileSerializer(request.user).data,
            }
        )


class ChangePasswordView(APIView):
    """
    POST /api/v1/auth/change-password/

    Change password while logged in.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verify old password
        if not request.user.check_password(
            serializer.validated_data['old_password']
        ):
            return Response(
                {'error': 'Current password is incorrect.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Set new password
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()

        return Response({'message': 'Password changed successfully!'})


class UserStatsView(APIView):
    """
    GET /api/v1/auth/stats/

    Returns user's detection statistics.
    Used in dashboard.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # Get detection stats from related model
        from detection.models import DetectionResult
        detections = DetectionResult.objects.filter(user=user)

        total      = detections.count()
        fake_count = detections.filter(verdict='FAKE').count()
        real_count = detections.filter(verdict='REAL').count()
        uncertain  = detections.filter(verdict='UNCERTAIN').count()

        # Recent 5 checks
        recent = detections.order_by('-created_at')[:5]
        from detection.serializers import DetectionHistorySerializer
        recent_data = DetectionHistorySerializer(recent, many=True).data

        return Response({
            'credibility_score': user.credibility_score,
            'credibility_level': user.credibility_level,
            'total_checks':      total,
            'fake_detected':     fake_count,
            'real_confirmed':    real_count,
            'uncertain':         uncertain,
            'correct_flags':     user.correct_flags,
            'recent_checks':     recent_data,
        })