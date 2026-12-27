from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    # Django admin panel - manage database visually
    path('admin/', admin.site.urls),

    # API routes - all our apps' URLs
    # 'api/v1/' prefix = versioning (if we change API later, 
    # old apps using v1 still work while new ones use v2)
    path('api/v1/auth/', include('accounts.urls')),
    path('api/v1/detect/', include('detection.urls')),
    path('api/v1/verify/', include('verification.urls')),
    path('api/v1/analytics/', include('analytics.urls')),

    # JWT token refresh endpoint
    path('api/v1/auth/token/refresh/', TokenRefreshView.as_view()),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)