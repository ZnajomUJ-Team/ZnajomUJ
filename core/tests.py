from django.test import TestCase, override_settings
from django.urls import reverse


class HomePageTests(TestCase):
    def test_home_page_returns_200(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)

    def test_home_page_extends_base_template(self):
        response = self.client.get(reverse("core:home"))
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, '<html lang="pl">')


MOCKUP_URL_NAMES = [
    "core:mockup_index",
    "core:mockup_edition",
    "core:mockup_signup",
    "core:mockup_questionnaire",
    "core:mockup_questionnaire_closed",
    "core:mockup_result",
    "core:mockup_result_none",
    "core:mockup_survey",
]


class MockupPagesTests(TestCase):
    @override_settings(DEBUG=True)
    def test_mockups_render_in_development(self):
        for name in MOCKUP_URL_NAMES:
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Makieta")

    @override_settings(DEBUG=False)
    def test_mockups_are_hidden_in_production(self):
        for name in MOCKUP_URL_NAMES:
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 404)
