from django.conf import settings
from django.db import models

from django.core.validators import FileExtensionValidator
from apps.social.validators import validate_image
from django.core.exceptions import ValidationError




class Publication(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="publications",
    )
    content = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Publication de {self.author}"


class MediaType(models.TextChoices):
    IMAGE = "image", "Image"
    VIDEO = "video", "Vidéo"

class PublicationMedia(models.Model):
    publication = models.ForeignKey(
        Publication,
        on_delete=models.CASCADE,
        related_name="media",
    )
    file = models.FileField(
        upload_to="publication_media/",
        validators=[
            FileExtensionValidator(
                allowed_extensions=["jpg", "jpeg", "png", "webp", "mp4", "webm"],
                message="Les formats autorisés sont JPG, JPEG, PNG, WEBP, MP4 et WEBM.",
            )
        ],
    )
    media_type = models.CharField(
        max_length=5,
        choices=MediaType.choices,
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    position = models.PositiveIntegerField(default=0)


    def clean(self):
        super().clean()

        if not self.file:
            return

        extension = self.file.name.rsplit(".", 1)[-1].lower()

        image_extensions = {"jpg", "jpeg", "png", "webp"}
        video_extensions = {"mp4", "webm"}

        if self.media_type == MediaType.IMAGE:
            if extension not in image_extensions:
                raise ValidationError({
                    "file": "Une image doit être au format JPG, JPEG, PNG ou WEBP."
            })

            validate_image(self.file)

        elif self.media_type == MediaType.VIDEO:
            if extension not in video_extensions:
                raise ValidationError({
                "file": "Une vidéo doit être au format MP4 ou WEBM."
            })


    def __str__(self):
        return f"Media pour {self.publication}"


class PublicationLike(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="publication_likes",
    )
    publication = models.ForeignKey(
        Publication,
        on_delete=models.CASCADE,
        related_name="likes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "publication"],
                name="unique_user_publication_like",
            )
        ]
    def __str__(self):
        return f"{self.user} aime {self.publication}"