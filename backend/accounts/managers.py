from django.contrib.auth.models import BaseUserManager


class UserManager(BaseUserManager):
    """
    Custom manager for our User model.
    Needed because we use email as login instead of username.
    """

    def create_user(self, email, username, password=None, **extra_fields):
        """
        Creates a normal user.
        Called when someone registers on the website.
        """
        if not email:
            raise ValueError('Email address is required')
        if not username:
            raise ValueError('Username is required')

        # Normalize email: makes JOHN@GMAIL.COM → john@gmail.com
        email = self.normalize_email(email)

        # Create the user object (not saved to DB yet)
        user = self.model(
            email=email,
            username=username,
            **extra_fields
        )

        # Hash the password (never store plain text passwords!)
        user.set_password(password)

        # Save to database
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        """
        Creates an admin user.
        Called when you run: python manage.py createsuperuser
        """
        # Force these fields to True for admin
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True')

        return self.create_user(email, username, password, **extra_fields)