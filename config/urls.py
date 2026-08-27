"""Root URL configuration: routes are split per module via include()."""
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("cms/", include("apps.articles.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("crawler/", include("apps.crawler.urls")),
    # Home page is the published-article feed; keep /articles/ working
    # by redirecting old URLs to the new locations.
    path("articles/", RedirectView.as_view(pattern_name="public:article_list")),
    path("articles/<int:pk>/", RedirectView.as_view(pattern_name="public:article_detail")),
    path("", include("apps.public.urls")),
]
