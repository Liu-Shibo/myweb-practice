"""Forms for the web crawler app."""
from django import forms
from django.core.validators import URLValidator


class CrawlForm(forms.Form):
    """URL input; only http/https schemes are accepted (SSRF guard)."""

    url = forms.URLField(validators=[URLValidator(schemes=["http", "https"])])
