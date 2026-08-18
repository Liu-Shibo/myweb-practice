"""Root URL configuration: routes are split per module via include()."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("cms/", include("apps.articles.urls")),
    path("articles/", include("apps.public.urls")),
    path("", include("apps.analytics.urls")),
]
