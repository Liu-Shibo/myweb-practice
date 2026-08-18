from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model: extends AbstractUser with a role field.

    Writer can only manage their own articles; Admin can manage all
    articles and access the Django admin site.
    """

    class Role(models.TextChoices):
        WRITER = "writer", "Writer"
        ADMIN = "admin", "Admin"

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.WRITER,
        help_text="Writer can only manage their own articles; "
                  "Admin can manage everything and access /admin/.",
    )

    def __str__(self):
        return self.username
