from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model for FakeGuard.

    Why custom? Django's default User model only has basic fields.
    We need extra fields like:
    - credibility_score (gamification feature)
    - total_checks (how many articles checked)
    - preferred_language (for multilingual support)

    AbstractBaseUser = gives us password hashing, login methods
    PermissionsMixin = gives us is_staff, is_superuser, groups, permissions
    """

    # ── Core Fields ──────────────────────────────────────────
    email = models.EmailField(
        unique=True,
        help_text='Used as the login identifier'
    )
    username = models.CharField(
        max_length=50,
        unique=True,
        help_text='Public display name'
    )
    full_name = models.CharField(max_length=150, blank=True)

    # ── Account Status ────────────────────────────────────────
    is_active = models.BooleanField(
        default=True,
        help_text='Uncheck to disable account without deleting'
    )
    is_staff = models.BooleanField(
        default=False,
        help_text='Can access Django admin panel'
    )
    is_verified = models.BooleanField(
        default=False,
        help_text='Email verified by user'
    )

    # ── Timestamps ────────────────────────────────────────────
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True, blank=True)
    last_active = models.DateTimeField(null=True, blank=True)

    # ── Gamification (Credibility Score Feature) ──────────────
    # Score goes up when user correctly identifies fake/real news
    # Goes down when user shares fake news
    credibility_score = models.IntegerField(
        default=50,
        help_text='User credibility score 0-100'
    )
    total_checks = models.IntegerField(
        default=0,
        help_text='Total number of news articles checked'
    )
    correct_flags = models.IntegerField(
        default=0,
        help_text='Number of times user correctly flagged fake news'
    )

    # ── Preferences ───────────────────────────────────────────
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('hi', 'Hindi'),
        ('or', 'Odia'),
        ('bn', 'Bengali'),
        ('te', 'Telugu'),
        ('ta', 'Tamil'),
    ]
    preferred_language = models.CharField(
        max_length=5,
        choices=LANGUAGE_CHOICES,
        default='en'
    )
    receive_alerts = models.BooleanField(
        default=True,
        help_text='Receive fake news alerts for saved topics'
    )

    # ── Tell Django to use our UserManager ────────────────────
    objects = UserManager()

    # ── Login field: use email instead of username ─────────────
    USERNAME_FIELD = 'email'

    # ── Required when creating superuser ──────────────────────
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.username} ({self.email})'

    @property
    def credibility_level(self):
        """
        Returns a human-readable credibility level.
        Used to display badge on user profile.
        """
        if self.credibility_score >= 80:
            return 'Trusted'
        elif self.credibility_score >= 60:
            return 'Reliable'
        elif self.credibility_score >= 40:
            return 'Neutral'
        elif self.credibility_score >= 20:
            return 'Questionable'
        else:
            return 'Unreliable'

    def update_credibility(self, was_correct: bool):
        """
        Updates credibility score after user flags an article.
        Correct flag = +2 points, Wrong flag = -3 points
        Score is always kept between 0 and 100.
        """
        if was_correct:
            self.credibility_score = min(100, self.credibility_score + 2)
            self.correct_flags += 1
        else:
            self.credibility_score = max(0, self.credibility_score - 3)
        self.total_checks += 1
        self.save(update_fields=[
            'credibility_score', 'total_checks', 'correct_flags'
        ])