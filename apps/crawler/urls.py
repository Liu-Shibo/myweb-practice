"""URL routes for the crawler app."""
from django.urls import path

from . import views

app_name = "crawler"

urlpatterns = [
    path("", views.home, name="home"),
    path("download/txt/", views.download_txt, name="download_txt"),
    path("download/docx/", views.download_docx, name="download_docx"),
]
