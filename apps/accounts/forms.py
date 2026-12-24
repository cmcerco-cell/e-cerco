
from .models import User
from django.contrib.auth.forms import UserCreationForm
from django import forms
from apps.academics.models import Filiere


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



