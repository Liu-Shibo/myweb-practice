"""URL routes for the analytics app (home page)."""
from django.urls import path

from . import views

app_name = "analytics"

urlpatterns = [
    path("", views.home, name="home"),
]
