from django.conf import settings
from django.db import models
from django.urls import reverse


class Article(models.Model):
    """Article: title, body, publication status, author and timestamps."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=200)
    content = models.TextField()
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="articles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            # The public feed filters by "published + newest first",
            # so a composite index keeps that query fast.
            models.Index(fields=["status", "-created_at"], name="art_status_created_idx"),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        # public:article_detail is defined in Phase 3; until then Django
        # admin simply hides its "View on site" link (NoReverseMatch is
        # caught by ModelAdmin._get_view_on_site_url).
        return reverse("public:article_detail", kwargs={"pk": self.pk})
