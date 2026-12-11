from django.db import models


class Secteur(models.TextChoices):
    INDUSTRIEL = "industriel", "Industriel"
    TERTIAIRE = "tertiaire", "Tertiaire"


class Niveau(models.TextChoices):
    L1 = "L1", "Licence 1"
    L2 = "L2", "Licence 2"
    L3 = "L3", "Licence 3"
    M1 = "M1", "Master 1"
    M2 = "M2", "Master 2"


class Filiere(models.Model):
    nom = models.CharField(max_length=150, unique=True)
    secteur = models.CharField(max_length=20, choices=Secteur.choices)
    description = models.TextField(blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "filière"
        verbose_name_plural = "filières"

    def __str__(self):
        return self.nom