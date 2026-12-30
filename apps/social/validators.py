from PIL import Image, UnidentifiedImageError
from django.core.exceptions import ValidationError



def validate_image(file):
    try:
        img = Image.open(file)
        if img.format not in ["JPEG", "PNG", "WEBP"]:
            raise ValidationError(
                "Les formats autorisés sont JPEG, PNG et WEBP."
            )
        img.verify()
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValidationError(
            "Le fichier téléchargé n'est pas une image valide."
        )
    finally:
        file.seek(0)