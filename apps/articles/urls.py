from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "cms"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="cms:article_list"), name="home"),
    path("articles/", views.cms_article_list, name="article_list"),
    path("articles/create/", views.article_create, name="article_create"),
    path("articles/<int:pk>/edit/", views.article_update, name="article_update"),
    path("articles/<int:pk>/delete/", views.article_delete, name="article_delete"),
]
