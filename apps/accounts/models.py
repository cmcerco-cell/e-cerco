from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ETUDIANT = "etudiant", "Étudiant"
        ADMIN = "admin", "Administrateur"
        SUPER_ADMIN = "super_admin", "Super-administrateur"

    email = models.EmailField(null=True, blank=True, unique=True)
    phone = models.CharField(max_length=20, null=True, blank=True, unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ETUDIANT)
    is_private = models.BooleanField(default=False)

    def __str__(self):
        return self.get_username()
