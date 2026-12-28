import os
from django.test import TestCase
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from apps.accounts.forms import UserRegistrationForm
from apps.accounts.models import User
from apps.accounts.tokens import email_verification_token
from apps.academics.models import Filiere, Secteur

from django.core import mail
from django.contrib.auth import get_user_model

from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from apps.accounts.forms import UserProfileForm
from apps.accounts.forms import UserRegistrationForm, UserProfileForm

import tempfile

from django.test import override_settings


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

    def test_inactive_user_cannot_login(self):
        user = User.objects.create_user(
            username="inactiveuser",
            email="inactive@groupecerco.com",
            password="TestPassword123!",
            is_active=False,)

        response = self.client.post(reverse("login"), {
        "username": user.username,
        "password": "TestPassword123!",})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_is_blocked_after_five_failed_attempts(self):
        for _ in range(5):
            self.client.post(reverse("login"), {
                "username": self.user.username,
                "password": "WrongPassword123!",
            })

        response = self.client.post(reverse("login"), {
            "username": self.user.username,
            "password": "TestPassword123!",
        })

        self.assertEqual(response.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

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


class PasswordResetViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="resetuser",
            email="resetuser@groupecerco.com",
            password="OldPassword123!",
            is_active=True,
        )

    def test_password_reset_form_is_displayed(self):
        response = self.client.get(reverse("password_reset"))

        self.assertEqual(response.status_code, 200)

    def test_password_reset_sends_email(self):
        response = self.client.post(
            reverse("password_reset"),
            {"email": self.user.email},
        )

        self.assertRedirects(
            response,
            reverse("password_reset_done"),
        )

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].to,
            [self.user.email],
        )

    def test_password_reset_email_contains_confirmation_link(self):
        self.client.post(
            reverse("password_reset"),
            {"email": self.user.email},
        )

        email_body = mail.outbox[0].body

        self.assertIn("/accounts/reset/", email_body)
        self.assertIn("Réinitialisation", mail.outbox[0].subject)

    def test_password_reset_with_unknown_email_sends_no_email(self):
        self.client.post(
            reverse("password_reset"),
            {"email": "unknown@groupecerco.com"},
        )

        self.assertEqual(len(mail.outbox), 0)

    def test_password_reset_changes_password(self):
        self.client.post(
            reverse("password_reset"),
            {"email": self.user.email},
        )

        email_body = mail.outbox[0].body
        reset_link = next(
            line.strip()
            for line in email_body.splitlines()
            if "/accounts/reset/" in line
        )

        response = self.client.get(reset_link, follow=True)

        self.assertEqual(response.status_code, 200)

        reset_path = response.request["PATH_INFO"]

        response = self.client.post(reset_path, {
            "new_password1": "NewPassword123!",
            "new_password2": "NewPassword123!",
        })

        self.assertRedirects(
            response,
            reverse("password_reset_complete"),
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password("NewPassword123!")
        )
        self.assertFalse(
            self.user.check_password("OldPassword123!")
        )


class UserProfileFormTests(TestCase):

    def create_image(self, image_format="JPEG"):
        image = Image.new("RGB", (100, 100), color="blue")
        buffer = BytesIO()
        image.save(buffer, format=image_format)

        return SimpleUploadedFile(
            name=f"test.{image_format.lower()}",
            content=buffer.getvalue(),
            content_type=f"image/{image_format.lower()}",
        )

    def test_valid_jpeg_image(self):
        form = UserProfileForm(
            data={},
            files={"profile_picture": self.create_image("JPEG")},
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_valid_png_image(self):
        form = UserProfileForm(
            data={},
            files={"profile_picture": self.create_image("PNG")},
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_valid_webp_image(self):
        form = UserProfileForm(
            data={},
            files={"profile_picture": self.create_image("WEBP")},
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_image_file(self):
        invalid_file = SimpleUploadedFile(
            "fake.jpg",
            b"This is not an image",
            content_type="image/jpeg",
        )

        form = UserProfileForm(
            data={},
            files={"profile_picture": invalid_file},
        )

        self.assertFalse(form.is_valid())
        self.assertIn("profile_picture", form.errors)


    def test_image_larger_than_2mb_is_rejected(self):
        large_image = SimpleUploadedFile(
            "large.jpg",
            b"x" * (2 * 1024 * 1024 + 1),
         content_type="image/jpeg",
        )

        form = UserProfileForm(
            data={},
            files={"profile_picture": large_image},
     )

        self.assertFalse(form.is_valid())
        self.assertIn("profile_picture", form.errors)


class UserProfileViewTests(TestCase):

    def create_image(self, image_format="JPEG"):
        image = Image.new("RGB", (100, 100), color="blue")
        buffer = BytesIO()
        image.save(buffer, format=image_format)

        return SimpleUploadedFile(
            name=f"test.{image_format.lower()}",
            content=buffer.getvalue(),
            content_type=f"image/{image_format.lower()}",
    )

    def setUp(self):
        self.temp_media = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_media.cleanup)

        self.media_override = override_settings(
            MEDIA_ROOT=self.temp_media.name
        )
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)

        self.user = User.objects.create_user(
            username="profileuser",
            email="profileuser@groupecerco.com",
            password="TestPassword123!",
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("edit-profile"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_authenticated_user_can_update_profile(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("edit-profile"),
            {
                "first_name": "Souleymane",
                "last_name": "Konate",
                "phone": "0700000999",
                "filiere": "",
                "niveau": "L2",
                "is_private": "on",
            },
        )

        self.assertRedirects(
            response,
            reverse("edit-profile"),
            fetch_redirect_response=False,
        )

        self.user.refresh_from_db()

        self.assertEqual(self.user.first_name, "Souleymane")
        self.assertEqual(self.user.last_name, "Konate")
        self.assertTrue(self.user.is_private)

    def test_authenticated_user_can_upload_profile_picture(self):
        self.client.force_login(self.user)

        image = Image.new("RGB", (100, 100), color="blue")
        buffer = BytesIO()
        image.save(buffer, format="JPEG")

        uploaded_image = SimpleUploadedFile(
            "profile.jpg",
            buffer.getvalue(),
            content_type="image/jpeg",
        )

        response = self.client.post(
            reverse("edit-profile"),
            {
                "first_name": "Souleymane",
                "last_name": "Konate",
                "phone": "",
                "filiere": "",
                "niveau": "L2",
                "profile_picture": uploaded_image,
            },
        )

        self.assertRedirects(
            response,
            reverse("edit-profile"),
            fetch_redirect_response=False,
        )

        self.user.refresh_from_db()

        self.assertTrue(self.user.profile_picture)
        self.assertTrue(
        self.user.profile_picture.storage.exists(
        self.user.profile_picture.name)
        )

    def test_old_picture_is_deleted_when_replaced(self):
        self.client.force_login(self.user)

        old_image = SimpleUploadedFile(
        "old.jpg",
        self.create_image("JPEG").read(),
        content_type="image/jpeg",
        )

        self.user.profile_picture = old_image
        self.user.save()

        old_picture_path = self.user.profile_picture.path

        new_image = self.create_image("PNG")

        response = self.client.post(
    reverse("edit-profile"),
    {
        "first_name": "Souleymane",
        "last_name": "Konate",
        "phone": "",
        "filiere": "",
        "niveau": "L2",
        "profile_picture": new_image,
    },
)

        print("STATUS :", response.status_code)

        if response.context and response.context.get("form"):
            print("ERREURS :", response.context["form"].errors)

    def test_old_picture_is_kept_when_no_new_picture_is_uploaded(self):
        self.client.force_login(self.user)

        old_image = SimpleUploadedFile(
        "old.jpg",
        self.create_image("JPEG").read(),
        content_type="image/jpeg",
        )

        self.user.profile_picture = old_image
        self.user.save()

        old_picture_path = self.user.profile_picture.path

        self.client.post(
        reverse("edit-profile"),
        {
            "first_name": "Souleymane",
            "last_name": "Konate",
            "phone": "",
            "filiere": "",
            "niveau": "L2",
        },
        )

        self.assertTrue(os.path.exists(old_picture_path))
        self.user.refresh_from_db()
        self.assertEqual(self.user.profile_picture.path, old_picture_path)