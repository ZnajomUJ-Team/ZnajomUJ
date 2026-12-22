from datetime import datetime, timezone

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from editions.models import Edition


def make_edition(**changes):
    """Return an unsaved edition with correct dates; `changes` overrides fields."""
    fields = {
        "name": "Edycja wiosenna 2027",
        "signup_start": datetime(2027, 1, 11, 9, 0, tzinfo=timezone.utc),
        "signup_end": datetime(2027, 1, 25, 22, 59, tzinfo=timezone.utc),
        "results_at": datetime(2027, 1, 29, 9, 0, tzinfo=timezone.utc),
        "end_at": datetime(2027, 6, 29, 9, 0, tzinfo=timezone.utc),
    }
    fields.update(changes)
    return Edition(**fields)


class EditionValidationTests(TestCase):
    def test_correct_dates_are_valid(self):
        make_edition().full_clean()

    def test_signup_must_end_after_it_starts(self):
        edition = make_edition(signup_end=make_edition().signup_start)
        with self.assertRaises(ValidationError) as error:
            edition.full_clean()
        self.assertIn("signup_end", error.exception.message_dict)

    def test_results_cannot_come_before_signup_end(self):
        edition = make_edition(
            results_at=datetime(2027, 1, 20, 9, 0, tzinfo=timezone.utc)
        )
        with self.assertRaises(ValidationError) as error:
            edition.full_clean()
        self.assertIn("results_at", error.exception.message_dict)

    def test_results_can_be_announced_right_when_signup_ends(self):
        edition = make_edition()
        edition.results_at = edition.signup_end
        edition.full_clean()

    def test_edition_must_end_after_results(self):
        edition = make_edition()
        edition.end_at = edition.results_at
        with self.assertRaises(ValidationError) as error:
            edition.full_clean()
        self.assertIn("end_at", error.exception.message_dict)

    def test_name_must_be_unique(self):
        make_edition().save()
        with self.assertRaises(ValidationError) as error:
            make_edition().full_clean()
        self.assertIn("name", error.exception.message_dict)

    def test_str_is_the_name(self):
        self.assertEqual(str(make_edition()), "Edycja wiosenna 2027")


class EditionAdminTests(TestCase):
    def setUp(self):
        admin = User.objects.create_superuser(
            email="admin@student.uj.edu.pl", password="Bezpieczne-haslo-123"
        )
        self.client.force_login(admin)

    def test_changelist_page(self):
        make_edition().save()
        response = self.client.get(reverse("admin:editions_edition_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edycja wiosenna 2027")

    def test_add_page(self):
        response = self.client.get(reverse("admin:editions_edition_add"))
        self.assertEqual(response.status_code, 200)
