import environ
import os
from pathlib import Path
from datetime import timedelta

# =============================================
# BASE DIRECTORY
# =============================================
# BASE_DIR points to the 'backend' folder
# Path(__file__) = current file (settings.py)
# .parent.parent = go up 2 levels to backend/
BASE_DIR = Path(__file__).resolve().parent.parent

# =============================================
# LOAD .env FILE
# =============================================
# This reads all values from our .env file
# so we can use env('DB_PASSWORD') etc.
env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / '.env')

# =============================================
# CORE DJANGO SETTINGS
# =============================================
SECRET_KEY = env('SECRET_KEY')
DEBUG = env('DEBUG')
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['*'])

# =============================================
# INSTALLED APPS
# =============================================
# Django needs to know about every app we use
INSTALLED_APPS = [
    # Built-in Django apps (always needed)
    'django.contrib.admin',       # Admin panel at /admin
    'django.contrib.auth',        # User login system
    'django.contrib.contenttypes',# Database content types
    'django.contrib.sessions',    # Session management
    'django.contrib.messages',    # Flash messages
    'django.contrib.staticfiles', # CSS/JS files

    # Third party packages we installed
    'rest_framework',             # Makes Django an API server
    'rest_framework_simplejwt',   # JWT token authentication
    'rest_framework_simplejwt.token_blacklist',  # ← ADD THIS LINE
    'corsheaders',                # Allow frontend to call backend
    'django_celery_results',      # Store Celery task results
    'django_celery_beat',         # Schedule periodic tasks

    # OUR apps (we will create these)
    'accounts',    # User registration, login, profile
    'detection',   # Core fake news detection
    'verification',# Multi-source cross-verification  
    'analytics',   # Trends and statistics
]

# =============================================
# MIDDLEWARE
# =============================================
# Middleware = functions that run on EVERY request
# Order matters! CORS must be first
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',          # ← MUST BE FIRST
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',     # Serves static files
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',      # Security: prevents CSRF attacks
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'  # Main URL configuration file

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

# =============================================
# DATABASE (PostgreSQL)
# =============================================
# We use PostgreSQL instead of SQLite because:
# - Handles thousands of users simultaneously
# - Better performance for complex queries
# - Industry standard for production apps
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('DB_NAME', default='fakenews_db'),
        'USER': env('DB_USER', default='postgres'),
        'PASSWORD': env('DB_PASSWORD', default='postgres'),
        'HOST': env('DB_HOST', default='localhost'),
        'PORT': env('DB_PORT', default='5432'),
        'OPTIONS': {
            # Keep DB connections alive (better performance)
            'connect_timeout': 10,
        },
    }
}

# =============================================
# REDIS & CELERY CONFIGURATION
# =============================================
REDIS_URL = env('REDIS_URL', default='redis://localhost:6379/0')

# Celery uses Redis to pass messages to background workers
CELERY_BROKER_URL = REDIS_URL

# Store task results in our PostgreSQL database
CELERY_RESULT_BACKEND = 'django-db'
CELERY_CACHE_BACKEND = 'django-cache'

# Data format for messages
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'

# Timezone (change to your timezone)
CELERY_TIMEZONE = 'Asia/Kolkata'

# =============================================
# CACHE (Redis)
# =============================================
# Cache stores frequently accessed data in memory
# Example: If 100 people check the same article,
# we only run ML model once and cache the result
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
        'TIMEOUT': 300,  # Cache expires after 5 minutes
    }
}

# =============================================
# REST FRAMEWORK SETTINGS
# =============================================
REST_FRAMEWORK = {
    # How to authenticate users
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),

    # Who can access APIs
    # IsAuthenticatedOrReadOnly = logged in users can read+write, 
    # anonymous users can only read
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ),

    # Rate limiting - prevents API abuse
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',  # Non-logged users
        'rest_framework.throttling.UserRateThrottle',  # Logged-in users
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '30/hour',   # Anonymous: max 30 requests/hour
        'user': '500/hour',  # Users: max 500 requests/hour
    },

    # Pagination - returns 20 results per page
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# =============================================
# JWT SETTINGS
# =============================================
# JWT = JSON Web Token = secure login token
# User logs in → gets access token (2 hours) + refresh token (7 days)
# After 2 hours, use refresh token to get new access token (no re-login needed)
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=2),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,   # Give new refresh token each time
    'BLACKLIST_AFTER_ROTATION': True,# Old refresh token becomes invalid
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# =============================================
# CORS SETTINGS
# =============================================
# CORS = Cross-Origin Resource Sharing
# Browser security feature - blocks requests between different origins
# Origin = protocol + domain + port (http://localhost:3000)
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS', default=[
    'http://localhost:3000',  # Our Next.js frontend
])
CORS_ALLOW_CREDENTIALS = True  # Allow sending cookies with requests
CORS_ALLOW_HEADERS = [
    'accept', 'accept-encoding', 'authorization',
    'content-type', 'dnt', 'origin', 'user-agent',
    'x-csrftoken', 'x-requested-with',
]

# =============================================
# STATIC & MEDIA FILES
# =============================================
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # Collected static files
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'  # Uploaded files stored here

# =============================================
# CUSTOM USER MODEL
# =============================================
# We'll create our own User model with extra fields
# (credibility score, check history, etc.)
AUTH_USER_MODEL = 'accounts.User'

# =============================================
# ML MODEL SETTINGS
# =============================================
# Path where our trained DistilBERT model is saved
ML_MODELS_DIR = BASE_DIR / 'ml_models' / 'saved'

# =============================================
# API KEYS
# =============================================
NEWSAPI_KEY = env('NEWSAPI_KEY', default='')
GNEWS_API_KEY = env('GNEWS_API_KEY', default='')
GOOGLE_FACT_CHECK_API_KEY = env('GOOGLE_FACT_CHECK_API_KEY', default='')
GEMINI_API_KEY = env('GEMINI_API_KEY', default='')

# =============================================
# SECURITY (for production later)
# =============================================
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Password validation rules
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# =============================================
# LOGGING (See errors clearly in terminal)
# =============================================
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
        },
        'ml_models': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}