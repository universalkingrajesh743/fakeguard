from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # Register new account
    path('register/', views.RegisterView.as_view(), name='auth-register'),

    # Login with email + password
    path('login/', views.LoginView.as_view(), name='auth-login'),

    # Logout (blacklist refresh token)
    path('logout/', views.LogoutView.as_view(), name='auth-logout'),

    # Get or update profile
    path('profile/', views.ProfileView.as_view(), name='auth-profile'),

    # Change password
    path('change-password/', views.ChangePasswordView.as_view(), name='auth-change-password'),

    # User stats for dashboard
    path('stats/', views.UserStatsView.as_view(), name='auth-stats'),

    # Refresh access token using refresh token
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
]