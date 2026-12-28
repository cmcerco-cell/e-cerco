
from .models import User
from django.contrib.auth.forms import UserCreationForm
from django import forms
from apps.academics.models import Filiere
from PIL import Image


class UserRegistrationForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        queryset = Filiere.objects.filter(active=True)
        self.fields["filiere"].queryset = queryset
    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "filiere",
            "niveau",
        ]

    def clean_email(self):
        email = self.cleaned_data.get("email")
        email_domain = email.lower().endswith("@groupecerco.com")

        if not email_domain:
            raise forms.ValidationError(
                "Veuillez utiliser un email avec le domaine @groupecerco.com."
            )

        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Cet email est déjà utilisé.")

        return email


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "phone",
            "filiere",
            "niveau",
            "profile_picture",
            "is_private",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["filiere"].queryset = Filiere.objects.filter(active=True)

    def clean_profile_picture(self):
        image = self.cleaned_data.get("profile_picture")

        if not image:
            return image

        if image.size > 2 * 1024 * 1024:
            raise forms.ValidationError(
            "La photo ne doit pas dépasser 2 Mo."
        )

        try:
            img = Image.open(image)

            if img.format not in ["JPEG", "PNG", "WEBP"]:
                raise forms.ValidationError(
                "Formats acceptés : JPEG, PNG et WebP."
            )

            img.verify()
            image.seek(0)

        except (Image.UnidentifiedImageError, OSError):
            raise forms.ValidationError(
            "Le fichier envoyé n'est pas une image valide."
        )

        return image


