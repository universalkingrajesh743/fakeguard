from django.urls import path
from . import views

urlpatterns = [
    # Run verification on text or existing detection
    path('check/', views.VerifyNewsView.as_view(), name='verify-check'),

    # Get saved verification result
    path('result/<int:detection_id>/', views.VerificationDetailView.as_view(), name='verify-detail'),
]