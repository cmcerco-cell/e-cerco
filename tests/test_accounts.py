from django.test import TestCase
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from apps.accounts.forms import UserRegistrationForm
from apps.accounts.models import User
from apps.accounts.tokens import email_verification_token
from apps.academics.models import Filiere, Secteur


class UserRegistrationFormTests(TestCase):

    def setUp(self):
        self.filiere = Filiere.objects.create(
            nom="Développement Informatique",
            secteur=Secteur.TERTIAIRE,
            active=True,
        )

    def test_valid_email_domain(self):
        form = UserRegistrationForm(data={
            "username": "testuser",
            "first_name": "Test",
            "last_name": "User",
            "email": "test@groupecerco.com",
            "phone": "0700000001",
            "filiere": self.filiere.pk,
            "niveau": "L2",
            "password1": "TestPassword123!",
            "password2": "TestPassword123!",
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_email_domain(self):
        form = UserRegistrationForm(data={
            "username": "testuser",
            "email": "test@gmail.com",
            "password1": "TestPassword123!",
            "password2": "TestPassword123!",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_duplicate_email(self):
        User.objects.create_user(
            username="existinguser",
            email="existing@groupecerco.com",
            password="TestPassword123!",
        )

        form = UserRegistrationForm(data={
            "username": "newuser",
            "email": "existing@groupecerco.com",
            "password1": "TestPassword123!",
            "password2": "TestPassword123!",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_only_active_filieres_are_available(self):
        inactive_filiere = Filiere.objects.create(
            nom="Réseaux Informatiques",
            secteur=Secteur.INDUSTRIEL,
            active=False,
        )

        form = UserRegistrationForm()

        self.assertIn(self.filiere, form.fields["filiere"].queryset)
        self.assertNotIn(
            inactive_filiere,
            form.fields["filiere"].queryset,
        )


class AuthenticationViewTests(TestCase):

    def setUp(self):
        self.filiere = Filiere.objects.create(
            nom="Développement Informatique",
            secteur=Secteur.TERTIAIRE,
            active=True,
        )

        self.user = User.objects.create_user(
            username="souly",
            email="souly@groupecerco.com",
            password="TestPassword123!",
        )

    def test_valid_registration_creates_user(self):
        response = self.client.post(reverse("register"), {
            "username": "newuser",
            "first_name": "New",
            "last_name": "User",
            "email": "newuser@groupecerco.com",
            "phone": "0700000010",
            "filiere": self.filiere.pk,
            "niveau": "L2",
            "password1": "TestPassword123!",
            "password2": "TestPassword123!",
        })

        self.assertRedirects(
            response,
            reverse("login"),
            fetch_redirect_response=False,
        )

        new_user = User.objects.get(username="newuser")
        self.assertTrue(new_user.check_password("TestPassword123!"))
        self.assertFalse(new_user.is_active)

    def test_valid_email_verification_activates_user(self):
        user = User.objects.create_user(
            username="inactiveuser",
            email="inactive@groupecerco.com",
            password="TestPassword123!",
            is_active=False,
        )

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token.make_token(user)

        response = self.client.get(
            reverse("verify-email", kwargs={
                "uidb64": uid,
                "token": token,
            })
        )

        user.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(user.is_active)

    def test_invalid_email_token_does_not_activate_user(self):
        user = User.objects.create_user(
            username="inactiveuser",
            email="inactive@groupecerco.com",
            password="TestPassword123!",
            is_active=False,
        )

        uid = urlsafe_base64_encode(force_bytes(user.pk))

        response = self.client.get(
            reverse("verify-email", kwargs={
                "uidb64": uid,
                "token": "invalid-token",
            })
        )

        user.refresh_from_db()

        self.assertEqual(response.status_code, 400)
        self.assertFalse(user.is_active)

    def test_email_verification_token_cannot_be_reused(self):
        user = User.objects.create_user(
            username="inactiveuser",
            email="inactive@groupecerco.com",
            password="TestPassword123!",
            is_active=False,
        )

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token.make_token(user)

        url = reverse("verify-email", kwargs={
            "uidb64": uid,
            "token": token,
        })

        first_response = self.client.get(url)
        second_response = self.client.get(url)

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 400)

    def test_valid_login(self):
        response = self.client.post(reverse("login"), {
            "username": "souly",
            "password": "TestPassword123!",
        })

        self.assertRedirects(
            response,
            reverse("core:home"),
            fetch_redirect_response=False,
        )

        self.assertEqual(
            self.client.session["_auth_user_id"],
            str(self.user.pk),
        )

    def test_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(
            response,
            reverse("core:home"),
            fetch_redirect_response=False,
        )

        self.assertNotIn("_auth_user_id", self.client.session)
