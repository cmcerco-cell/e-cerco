from pathlib import Path
import logging
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.social.models import Publication, PublicationMedia, MediaType

logger = logging.getLogger(__name__)
@transaction.atomic
def create_publication(author, content="", media_files=None):
    media_files = media_files or []

    if not content.strip() and not media_files:
        raise ValidationError(
            "Une publication doit contenir du texte ou au moins un média."
        )

    uploaded_files = []

    try:
        publication = Publication.objects.create(
            author=author,
            content=content,
        )

        image_extensions = {"jpg", "jpeg", "png", "webp"}
        video_extensions = {"mp4", "webm"}

        for position, media_file in enumerate(media_files):
            extension = Path(media_file.name).suffix.lower().lstrip(".")

            if extension in image_extensions:
                media_type = MediaType.IMAGE
            elif extension in video_extensions:
                media_type = MediaType.VIDEO
            else:
                raise ValidationError(
                    f"Extension de fichier non autorisée : {extension}"
                )

            media = PublicationMedia(
                publication=publication,
                file=media_file,
                media_type=media_type,
                position=position,
            )

            media.full_clean()

            # Enregistrer physiquement le fichier avant la sauvegarde SQL.
            media.file.save(media_file.name, media_file, save=False)

            # Mémoriser son chemin immédiatement après son enregistrement.
            uploaded_files.append(
                (media.file.storage, media.file.name)
            )

            media.save()

        return publication

    except Exception:
        for storage, file_name in uploaded_files:
            try:
                storage.delete(file_name)
            except Exception:
                logger.exception(
                    "Impossible de supprimer le fichier %s après un échec.",
                file_name,
            )

        raise