from django.urls import path
from . import views

urlpatterns = [
    # Site-wide stats (total checks, fake %, etc.)
    path('global/',       views.GlobalStatsView.as_view(),       name='analytics-global'),

    # Daily trend data for line chart
    path('trends/daily/', views.DailyTrendView.as_view(),        name='analytics-daily'),

    # Trending fake news topics
    path('trending/',     views.TrendingTopicsView.as_view(),     name='analytics-trending'),

    # Source credibility stats
    path('sources/',      views.SourceStatsView.as_view(),        name='analytics-sources'),

    # Pie chart data
    path('distribution/', views.VerdictDistributionView.as_view(),name='analytics-distribution'),

    # Personal user analytics
    path('user/',         views.UserAnalyticsView.as_view(),      name='analytics-user'),
]