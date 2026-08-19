from django.contrib import admin

from .models import Article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    """Article management in the built-in admin UI."""

    list_display = ("title", "status", "author", "created_at", "updated_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "content")
    readonly_fields = ("created_at", "updated_at")
    list_select_related = ("author",)
