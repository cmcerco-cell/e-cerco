import pytest
from django.urls import reverse

from apps.accounts.models import User


def test_health(client):
    response = client.get(reverse("health"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_user_default_role():
    user = User.objects.create_user(username="etudiant1", password="x-Strong-pass-123")
    assert user.role == User.Role.ETUDIANT
