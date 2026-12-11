from django.test import TestCase
from django.urls import reverse


class HomeViewTests(TestCase):
    def test_accueil_repond_200(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)

    def test_accueil_contient_le_nom_du_site(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "e-cerco")
