from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Register the custom user model with the built-in admin UI."""

    fieldsets = UserAdmin.fieldsets + (
        ("Role", {"fields": ("role",)}),
    )
