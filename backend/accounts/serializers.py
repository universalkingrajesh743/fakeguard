from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """
    Validates registration data.

    User sends:
    {
        "email":     "user@example.com",
        "username":  "john123",
        "password":  "securepass123",
        "password2": "securepass123",  ← confirm password
        "full_name": "John Doe"        ← optional
    }
    """

    # Extra field not in User model - just for validation
    password2 = serializers.CharField(
        write_only=True,  # Never returned in response
        required=True,
        help_text='Confirm your password'
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        help_text='Min 8 characters'
    )

    class Meta:
        model  = User
        fields = [
            'email', 'username', 'full_name',
            'password', 'password2',
            'preferred_language',
        ]
        extra_kwargs = {
            'full_name':          {'required': False},
            'preferred_language': {'required': False},
        }

    def validate_email(self, value):
        """Check email is not already registered."""
        if User.objects.filter(email=value.lower()).exists():
            raise serializers.ValidationError(
                'An account with this email already exists.'
            )
        return value.lower()

    def validate_username(self, value):
        """Check username is not taken."""
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                'This username is already taken.'
            )
        # Only allow letters, numbers, underscores
        if not value.replace('_', '').isalnum():
            raise serializers.ValidationError(
                'Username can only contain letters, numbers, and underscores.'
            )
        return value

    def validate(self, data):
        """Check passwords match."""
        if data['password'] != data['password2']:
            raise serializers.ValidationError({
                'password2': 'Passwords do not match.'
            })
        return data

    def create(self, validated_data):
        """Create the user after validation passes."""
        # Remove password2 - not needed for user creation
        validated_data.pop('password2')

        # create_user handles password hashing automatically
        user = User.objects.create_user(**validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    """
    Validates login credentials.

    User sends:
    {
        "email":    "user@example.com",
        "password": "securepass123"
    }
    """
    email    = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Returns user profile data.
    Used for GET /auth/profile/

    Returns:
    {
        "id": 1,
        "email": "user@example.com",
        "username": "john123",
        "credibility_score": 50,
        "credibility_level": "Neutral",
        "total_checks": 10,
        ...
    }
    """
    # Read-only computed properties from User model
    credibility_level = serializers.ReadOnlyField()

    class Meta:
        model  = User
        fields = [
            'id',
            'email',
            'username',
            'full_name',
            'credibility_score',
            'credibility_level',
            'total_checks',
            'correct_flags',
            'preferred_language',
            'receive_alerts',
            'is_verified',
            'date_joined',
            'last_active',
        ]
        # These cannot be changed via API
        read_only_fields = [
            'id', 'email', 'credibility_score',
            'credibility_level', 'total_checks',
            'correct_flags', 'is_verified', 'date_joined',
        ]


class UpdateProfileSerializer(serializers.ModelSerializer):
    """
    Allows user to update their profile.
    Only certain fields can be changed.
    """
    class Meta:
        model  = User
        fields = [
            'username',
            'full_name',
            'preferred_language',
            'receive_alerts',
        ]

    def validate_username(self, value):
        """Make sure new username isn't taken by someone else."""
        user = self.context['request'].user
        if User.objects.filter(username=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError('This username is already taken.')
        return value


class ChangePasswordSerializer(serializers.Serializer):
    """For changing password while logged in."""
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, min_length=8)
    confirm_password = serializers.CharField(required=True, write_only=True)

    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({
                'confirm_password': 'New passwords do not match.'
            })
        return data