from django.urls import path
from . import views

urlpatterns = [
    # Main detection endpoint
    # POST - analyze text or URL
    path('analyze/', views.DetectNewsView.as_view(), name='detect-analyze'),

    # Get single result by ID
    # GET - fetch specific result
    path('result/<int:pk>/', views.DetectionDetailView.as_view(), name='detect-detail'),

    # User's check history
    # GET - requires login
    path('history/', views.DetectionHistoryView.as_view(), name='detect-history'),

    # Recent public checks
    # GET - community feed
    path('recent/', views.RecentDetectionsView.as_view(), name='detect-recent'),

    # ML model status
    # GET - check if model is ready
    path('status/', views.ModelStatusView.as_view(), name='detect-status'),

    path('explain/',  views.ExplainDetectionView.as_view(), name='detect-explain'),  

]