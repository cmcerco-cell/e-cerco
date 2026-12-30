import os
import tempfile

from django.test import override_settings
from django.test import TestCase
from django.contrib.auth import get_user_model

from apps.social.models import Publication
from apps.social.models import Publication, PublicationMedia, MediaType

from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from apps.social.validators import validate_image

from apps.social.models import PublicationMedia, MediaType
from apps.social.services import create_publication

from apps.social.models import PublicationMedia, MediaType
from apps.social.services import create_publication

import tempfile
from django.test import override_settings
from django.urls import reverse
from django.db import IntegrityError
from apps.social.models import PublicationLike
from apps.social.services import like_publication, unlike_publication

from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.social.models import Publication, PublicationLike

from django.test import RequestFactory
from unittest.mock import patch
from apps.social.views import feed

User = get_user_model()


class PublicationModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="socialuser",
            password="TestPassword123!",
        )

    def test_create_publication(self):
        publication = Publication.objects.create(
            author=self.user,
            content="Ma première publication",
        )

        self.assertEqual(publication.author, self.user)
        self.assertEqual(publication.content, "Ma première publication")

    def test_create_publication_without_content(self):
        publication = Publication.objects.create(
            author=self.user,
        )

        self.assertEqual(publication.content, "")

    def test_publication_dates_are_set_automatically(self):
        publication = Publication.objects.create(
            author=self.user,
            content="Test des dates",
        )

        self.assertIsNotNone(publication.created_at)
        self.assertIsNotNone(publication.updated_at)

    def test_publications_are_deleted_when_author_is_deleted(self):
        publication = Publication.objects.create(
            author=self.user,
            content="Publication à supprimer",
        )

        self.user.delete()

        self.assertFalse(
            Publication.objects.filter(pk=publication.pk).exists()
        )



class PublicationMediaModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="mediauser",
            password="TestPassword123!",
        )
        self.publication = Publication.objects.create(
            author=self.user,
            content="Publication avec média",
        )

    def test_create_image_media(self):
        media = PublicationMedia.objects.create(
            publication=self.publication,
            file="publication_media/photo.jpg",
            media_type=MediaType.IMAGE,
        )

        self.assertEqual(media.publication, self.publication)
        self.assertEqual(media.media_type, MediaType.IMAGE)

    def test_create_video_media(self):
        media = PublicationMedia.objects.create(
            publication=self.publication,
            file="publication_media/video.mp4",
            media_type=MediaType.VIDEO,
        )

        self.assertEqual(media.media_type, MediaType.VIDEO)

    def test_media_position_defaults_to_zero(self):
        media = PublicationMedia.objects.create(
            publication=self.publication,
            file="publication_media/photo.jpg",
            media_type=MediaType.IMAGE,
        )

        self.assertEqual(media.position, 0)

    def test_media_is_deleted_when_publication_is_deleted(self):
        media = PublicationMedia.objects.create(
            publication=self.publication,
            file="publication_media/photo.jpg",
            media_type=MediaType.IMAGE,
        )

        self.publication.delete()

        self.assertFalse(
            PublicationMedia.objects.filter(pk=media.pk).exists()
        )


class ImageValidatorTests(TestCase):

    def create_image(self, image_format):
        image = Image.new("RGB", (100, 100))
        buffer = BytesIO()
        image.save(buffer, format=image_format)
        buffer.seek(0)

        return SimpleUploadedFile(
            name=f"test.{image_format.lower()}",
            content=buffer.read(),
            content_type=f"image/{image_format.lower()}",
        )

    def test_valid_jpeg_image(self):
        image = self.create_image("JPEG")
        validate_image(image)

    def test_valid_png_image(self):
        image = self.create_image("PNG")
        validate_image(image)

    def test_text_file_is_rejected(self):
        file = SimpleUploadedFile(
            "fake.jpg",
            b"Ce n'est pas une image",
            content_type="image/jpeg",
        )

        with self.assertRaises(ValidationError):
            validate_image(file)

    def test_unsupported_image_format_is_rejected(self):
        image = self.create_image("GIF")

        with self.assertRaises(ValidationError):
            validate_image(image)


    def test_valid_webp_image(self):
        image = self.create_image("WEBP")
        validate_image(image)


    def test_file_cursor_is_reset_after_validation(self):
        image = self.create_image("JPEG")

        image.read(5)
        validate_image(image)

        self.assertEqual(image.tell(), 0)


    def test_file_cursor_is_reset_after_validation_error(self):
        file = SimpleUploadedFile(
            "fake.jpg",
            b"Ce n'est pas une image",
            content_type="image/jpeg",
        )

        with self.assertRaises(ValidationError):
            validate_image(file)

        self.assertEqual(file.tell(), 0)

class PublicationMediaValidationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="validationuser",
            password="TestPassword123!",
        )
        self.publication = Publication.objects.create(
            author=self.user,
            content="Test validation",
        )

    def create_image(self, image_format):
        image = Image.new("RGB", (100, 100))
        buffer = BytesIO()
        image.save(buffer, format=image_format)
        buffer.seek(0)

        return SimpleUploadedFile(
            name=f"test.{image_format.lower()}",
            content=buffer.read(),
            content_type=f"image/{image_format.lower()}",
        )

    def test_valid_image_is_accepted(self):
        media = PublicationMedia(
            publication=self.publication,
            file=self.create_image("JPEG"),
            media_type=MediaType.IMAGE,
        )

        media.full_clean()

    def test_invalid_image_is_rejected(self):
        file = SimpleUploadedFile(
            "fake.jpg",
            b"Not an image",
            content_type="image/jpeg",
        )

        media = PublicationMedia(
            publication=self.publication,
            file=file,
            media_type=MediaType.IMAGE,
        )

        with self.assertRaises(ValidationError):
            media.full_clean()

    def test_video_declared_as_image_is_rejected(self):
        file = SimpleUploadedFile(
            "video.mp4",
            b"fake video",
            content_type="video/mp4",
        )

        media = PublicationMedia(
            publication=self.publication,
            file=file,
            media_type=MediaType.IMAGE,
        )

        with self.assertRaises(ValidationError):
            media.full_clean()


    def test_image_declared_as_video_is_rejected(self):
        media = PublicationMedia(
            publication=self.publication,
            file=self.create_image("JPEG"),
            media_type=MediaType.VIDEO,
        )

        with self.assertRaises(ValidationError):
            media.full_clean()


    def test_video_declared_as_image_is_rejected(self):
        file = SimpleUploadedFile(
            "video.mp4",
            b"fake video",
            content_type="video/mp4",
    )

        media = PublicationMedia(
            publication=self.publication,
            file=file,
            media_type=MediaType.IMAGE,
    )

        with self.assertRaises(ValidationError):
            media.full_clean()


class PublicationServiceTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="serviceuser",
            password="TestPassword123!",
        )

    def test_empty_publication_is_rejected(self):
        with self.assertRaises(ValidationError):
            create_publication(
                author=self.user,
                content="",
                media_files=[],
            )

    def test_publication_with_text_only_is_accepted(self):
        publication = create_publication(
            author=self.user,
            content="Ma publication",
        )

        self.assertEqual(publication.content, "Ma publication")
        self.assertEqual(publication.author, self.user)
        self.assertEqual(publication.media.count(), 0)

    def test_publication_with_media_only_is_accepted(self):
        image = self.create_image("JPEG")

        publication = create_publication(
            author=self.user,
            media_files=[image],
        )

        self.assertEqual(publication.content, "")
        self.assertEqual(publication.media.count(), 1)
        self.assertEqual(
            publication.media.first().media_type,
            MediaType.IMAGE,
        )


    def create_image(self, image_format):
        image = Image.new("RGB", (100, 100))
        buffer = BytesIO()
        image.save(buffer, format=image_format)
        buffer.seek(0)

        return SimpleUploadedFile(
            name=f"test.{image_format.lower()}",
            content=buffer.read(),
            content_type=f"image/{image_format.lower()}",
        )


    def test_media_positions_follow_upload_order(self):
        images = [
            self.create_image("JPEG"),
            self.create_image("PNG"),
            self.create_image("WEBP"),
        ]

        publication = create_publication(
            author=self.user,
            content="Trois images",
            media_files=images,
        )

        positions = list(
            publication.media.order_by("position").values_list(
                "position", flat=True
            )
        )

        self.assertEqual(positions, [0, 1, 2])

    def test_invalid_media_rolls_back_publication_creation(self):
        invalid_file = SimpleUploadedFile(
            "fake.jpg",
            b"Not an image",
            content_type="image/jpeg",
        )

        initial_count = Publication.objects.count()

        with self.assertRaises(ValidationError):
            create_publication(
            author=self.user,
            content="Publication avec média invalide",
            media_files=[invalid_file],
        )

        self.assertEqual(Publication.objects.count(), initial_count)
        self.assertEqual(PublicationMedia.objects.count(), 0)

    def test_uploaded_files_are_deleted_when_transaction_fails(self):
        valid_image = self.create_image("JPEG")

        invalid_image = SimpleUploadedFile(
            "fake.jpg",
            b"Not an image",
            content_type="image/jpeg",
        )

        with self.assertRaises(ValidationError):
            create_publication(
                author=self.user,
                content="Test rollback fichiers",
                media_files=[valid_image, invalid_image],
            )

        self.assertFalse(
            PublicationMedia.objects.filter(
                publication__author=self.user,
                publication__content="Test rollback fichiers",
            ).exists()
        )

    @override_settings(MEDIA_ROOT=None)
    def test_uploaded_file_is_deleted_when_transaction_fails(self):
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                valid_image = self.create_image("JPEG")

                invalid_image = SimpleUploadedFile(
                    "fake.jpg",
                    b"Not an image",
                    content_type="image/jpeg",
                )

                with self.assertRaises(ValidationError):
                    create_publication(
                        author=self.user,
                        content="Test rollback fichiers",
                        media_files=[valid_image, invalid_image],
                    )

                uploaded_files = []

                for root, _, files in os.walk(media_root):
                    for filename in files:
                        uploaded_files.append(
                            os.path.join(root, filename)
                        )

                self.assertEqual(uploaded_files, [])

    def test_uploaded_file_is_kept_when_publication_succeeds(self):
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                image = self.create_image("JPEG")

                publication = create_publication(
                    author=self.user,
                    content="Publication valide",
                    media_files=[image],
                )

                media = publication.media.get()

                self.assertTrue(media.file.storage.exists(media.file.name))


class FeedViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="feeduser",
            password="TestPassword123!",
        )
        self.client.force_login(self.user)

    def test_feed_displays_publications_in_reverse_chronological_order(self):
        older = Publication.objects.create(
            author=self.user,
            content="Ancienne publication",
        )
        newer = Publication.objects.create(
            author=self.user,
            content="Publication récente",
        )

        response = self.client.get(reverse("social:feed"))

        self.assertEqual(response.status_code, 200)

        publications = list(response.context["publications"])

        self.assertEqual(
            [publication.pk for publication in publications],
            [newer.pk, older.pk],
        )


    def test_feed_displays_publication_with_its_media(self):
        publication = Publication.objects.create(
            author=self.user,
            content="Publication avec média",
        )

        media = PublicationMedia.objects.create(
            publication=publication,
            file=SimpleUploadedFile(
                "video.mp4",
                b"fake video content",
                content_type="video/mp4",
            ),
            media_type=MediaType.VIDEO,
        )

        response = self.client.get(reverse("social:feed"))

        self.assertEqual(response.status_code, 200)

        publications = list(response.context["publications"])

        self.assertEqual(len(publications), 1)
        self.assertEqual(publications[0], publication)

        self.assertEqual(
            list(publications[0].media.all()),
            [media],
        )

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("social:feed"))

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('social:feed')}",
     )

    def test_feed_displays_maximum_20_publications_per_page(self):
        Publication.objects.bulk_create([
            Publication(
                author=self.user,
                content=f"Publication {i}",
            )
            for i in range(25)
        ])

        response = self.client.get(reverse("social:feed"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["publications"]), 20)
        self.assertTrue(response.context["publications"].has_next())

    def test_feed_can_navigate_to_second_page(self):
        Publication.objects.bulk_create([
            Publication(
                author=self.user,
                content=f"Publication {i}",
            )   
            for i in range(25)
        ])

        response = self.client.get(
            reverse("social:feed"),
            {"page": 2},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["publications"]), 5)
        self.assertFalse(response.context["publications"].has_next())

    def test_feed_returns_first_page_for_invalid_page_number(self):
        Publication.objects.bulk_create([
            Publication(
                author=self.user,
                content=f"Publication {i}",
            )
            for i in range(25)
        ])

        response = self.client.get(
            reverse("social:feed"),
            {"page": "abc"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["publications"].number, 1)
        self.assertEqual(len(response.context["publications"]), 20)

    def test_feed_returns_last_page_for_out_of_range_page_number(self):
        Publication.objects.bulk_create([
            Publication(
                author=self.user,
                content=f"Publication {i}",
            )
            for i in range(25)
        ])

        response = self.client.get(
            reverse("social:feed"),
            {"page": 999},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["publications"].number, 2)
        self.assertEqual(len(response.context["publications"]), 5)



class PublicationLikeModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="likeuser",
            email="likeuser@groupecerco.com",
            password="TestPassword123!",
        )
        self.other_user = User.objects.create_user(
            username="otherlikeuser",
            email="otherlikeuser@groupecerco.com",
            password="TestPassword123!",
        )
        self.publication = Publication.objects.create(
            author=self.user,
            content="Publication à aimer",
        )

    def test_user_can_like_publication(self):
        like = PublicationLike.objects.create(
            user=self.other_user,
            publication=self.publication,
        )

        self.assertEqual(like.user, self.other_user)
        self.assertEqual(like.publication, self.publication)

    def test_user_cannot_like_same_publication_twice(self):
        PublicationLike.objects.create(
            user=self.other_user,
            publication=self.publication,
        )

        with self.assertRaises(IntegrityError):
            PublicationLike.objects.create(
                user=self.other_user,
                publication=self.publication,
            )

    def test_like_is_deleted_when_publication_is_deleted(self):
        like = PublicationLike.objects.create(
            user=self.other_user,
            publication=self.publication,
        )

        self.publication.delete()

        self.assertFalse(
            PublicationLike.objects.filter(pk=like.pk).exists()
        )

    def test_like_is_deleted_when_user_is_deleted(self):
        like = PublicationLike.objects.create(
            user=self.other_user,
            publication=self.publication,
        )

        self.other_user.delete()

        self.assertFalse(
            PublicationLike.objects.filter(pk=like.pk).exists()
        )



class PublicationLikeServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="serviceuser",
            email="serviceuser@groupecerco.com",
            password="TestPassword123!",
        )
        self.publication = Publication.objects.create(
            author=self.user,
            content="Publication de test",
        )

    def test_user_can_like_publication(self):
        like, created = like_publication(
            self.user,
            self.publication,
        )

        self.assertTrue(created)
        self.assertEqual(like.user, self.user)
        self.assertEqual(like.publication, self.publication)
        self.assertTrue(
            PublicationLike.objects.filter(
                user=self.user,
                publication=self.publication,
            ).exists()
        )

    def test_liking_twice_does_not_create_duplicate(self):
        first_like, first_created = like_publication(
            self.user,
            self.publication,
        )
        second_like, second_created = like_publication(
            self.user,
            self.publication,
        )

        self.assertTrue(first_created)
        self.assertFalse(second_created)
        self.assertEqual(first_like.pk, second_like.pk)
        self.assertEqual(PublicationLike.objects.count(), 1)

    def test_user_can_unlike_publication(self):
        like_publication(self.user, self.publication)

        deleted = unlike_publication(
            self.user,
            self.publication,
        )

        self.assertTrue(deleted)
        self.assertFalse(
            PublicationLike.objects.filter(
                user=self.user,
                publication=self.publication,
            ).exists()
        )

    def test_unliking_without_existing_like_returns_false(self):
        deleted = unlike_publication(
            self.user,
            self.publication,
        )

        self.assertFalse(deleted)
        self.assertEqual(PublicationLike.objects.count(), 0)



User = get_user_model()


class PublicationLikeViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="likeviewuser",
            email="likeviewuser@groupecerco.com",
            password="TestPassword123!",
        )

        self.publication = Publication.objects.create(
            author=self.user,
            content="Publication pour tester les Likes",
        )

        self.like_url = reverse(
            "social:like_publication",
            kwargs={"publication_id": self.publication.pk},
        )

        self.unlike_url = reverse(
            "social:unlike_publication",
            kwargs={"publication_id": self.publication.pk},
        )

    def test_authenticated_user_can_like_publication(self):
        self.client.force_login(self.user)

        response = self.client.post(self.like_url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("social:feed"))
        self.assertTrue(
            PublicationLike.objects.filter(
                user=self.user,
                publication=self.publication,
            ).exists()
        )

    def test_authenticated_user_can_unlike_publication(self):
        PublicationLike.objects.create(
            user=self.user,
            publication=self.publication,
        )
        self.client.force_login(self.user)

        response = self.client.post(self.unlike_url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("social:feed"))
        self.assertFalse(
            PublicationLike.objects.filter(
                user=self.user,
                publication=self.publication,
            ).exists()
        )

    def test_anonymous_user_cannot_like_publication(self):
        response = self.client.post(self.like_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)
        self.assertFalse(PublicationLike.objects.exists())

    def test_anonymous_user_cannot_unlike_publication(self):
        PublicationLike.objects.create(
            user=self.user,
            publication=self.publication,
        )

        response = self.client.post(self.unlike_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)
        self.assertTrue(PublicationLike.objects.exists())

    def test_get_request_cannot_like_publication(self):
        self.client.force_login(self.user)

        response = self.client.get(self.like_url)

        self.assertEqual(response.status_code, 405)
        self.assertFalse(PublicationLike.objects.exists())

    def test_get_request_cannot_unlike_publication(self):
        PublicationLike.objects.create(
            user=self.user,
            publication=self.publication,
        )
        self.client.force_login(self.user)

        response = self.client.get(self.unlike_url)

        self.assertEqual(response.status_code, 405)
        self.assertTrue(PublicationLike.objects.exists())

    def test_like_returns_404_for_nonexistent_publication(self):
        self.client.force_login(self.user)

        url = reverse(
            "social:like_publication",
            kwargs={"publication_id": 999999},
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)

    def test_unlike_returns_404_for_nonexistent_publication(self):
        self.client.force_login(self.user)

        url = reverse(
            "social:unlike_publication",
            kwargs={"publication_id": 999999},
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)


class PublicationFeedAnnotationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="feeduser",
            email="feeduser@groupecerco.com",
            password="testpassword123",
        )

        self.other_user = User.objects.create_user(
            username="otheruser",
            email="otheruser@groupecerco.com",
            password="testpassword123",
        )

        self.publication = Publication.objects.create(
            author=self.other_user,
            content="Publication de test",
        )
    def test_feed_displays_correct_likes_count(self):
        PublicationLike.objects.create(
            user=self.user,
            publication=self.publication,
        )

        third_user = User.objects.create_user(
            username="thirduser",
            email="thirduser@groupecerco.com",
            password="testpassword123",
        )

        PublicationLike.objects.create(
            user=third_user,
            publication=self.publication,
        )

        request = RequestFactory().get("/social/")
        request.user = self.user

        with patch("apps.social.views.render") as mocked_render:
            feed(request)

        publications = mocked_render.call_args.args[2]["publications"]
        publication = publications[0]

        self.assertEqual(publication.likes_count, 2)


    def test_feed_identifies_publications_liked_by_current_user(self):
        liked_publication = self.publication

        other_publication = Publication.objects.create(
            author=self.other_user,
            content="Autre publication",
        )

        PublicationLike.objects.create(
            user=self.user,
            publication=liked_publication,
        )

        request = RequestFactory().get("/social/")
        request.user = self.user

        with patch("apps.social.views.render") as mocked_render:
            feed(request)

        publications = mocked_render.call_args.args[2]["publications"]

        publications_by_id = {
            publication.id: publication
            for publication in publications
        }

        self.assertTrue(
            publications_by_id[liked_publication.id].is_liked
        )
        self.assertFalse(
            publications_by_id[other_publication.id].is_liked
        )