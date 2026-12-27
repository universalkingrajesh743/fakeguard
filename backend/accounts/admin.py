from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Customizes how User appears in Django admin panel.
    Go to localhost:8000/admin to see this.
    """

    # Columns shown in user list
    list_display = [
        'email', 'username', 'full_name',
        'credibility_score', 'credibility_level',
        'total_checks', 'is_active', 'date_joined'
    ]

    # Clickable filters on the right side
    list_filter = [
        'is_active', 'is_staff', 'is_verified',
        'preferred_language', 'date_joined'
    ]

    # Search by these fields
    search_fields = ['email', 'username', 'full_name']

    # Default sort order
    ordering = ['-date_joined']

    # Fields shown when EDITING a user
    fieldsets = (
        ('Login Info', {
            'fields': ('email', 'username', 'password')
        }),
        ('Personal Info', {
            'fields': ('full_name', 'preferred_language')
        }),
        ('Credibility & Stats', {
            'fields': (
                'credibility_score', 'total_checks',
                'correct_flags', 'receive_alerts'
            )
        }),
        ('Account Status', {
            'fields': (
                'is_active', 'is_staff', 'is_superuser',
                'is_verified'
            )
        }),
        ('Important Dates', {
            'fields': ('date_joined', 'last_login', 'last_active')
        }),
    )

    # Fields shown when CREATING a new user
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email', 'username', 'full_name',
                'password1', 'password2',
                'is_active', 'is_staff'
            ),
        }),
    )

    # These fields are read-only (can't be edited)
    readonly_fields = ['date_joined', 'last_login', 'last_active']