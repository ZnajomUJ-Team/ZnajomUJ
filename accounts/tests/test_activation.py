import re
from datetime import datetime, timedelta
from importlib import import_module
from smtplib import SMTPException
from unittest import mock

from django.apps import apps
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from accounts.activation import ActivationTokenGenerator
from accounts.models import User

EMAIL = "jan@student.uj.edu.pl"
PASSWORD = "Bezpieczne-haslo-123"
REGISTER_URL = reverse("accounts:register")
RESEND_URL = reverse("accounts:activation_resend")
LOGIN_URL = reverse("accounts:login")


def link_from(message):
    """Return the path of the activation link from an e-mail."""
    return re.search(r"http://testserver(/\S+)", message.body).group(1)


class ActivationTestCase(TestCase):
    def register(self, email=EMAIL, **extra):
        data = {"email": email, "password1": PASSWORD, "password2": PASSWORD}
        return self.client.post(REGISTER_URL, data, **extra)

    def register_and_get_link(self):
        self.register()
        return link_from(mail.outbox[-1])

    def get_user(self):
        return User.objects.get(email=EMAIL)

    def assertLinkInvalid(self, link):
        for method in (self.client.get, self.client.post):
            response = method(link)
            self.assertTemplateUsed(response, "accounts/activation_invalid.html")
            self.assertContains(response, f'href="{RESEND_URL}"')


class ActivationEmailTests(ActivationTestCase):
    def test_registration_sends_activation_link(self):
        self.register()
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, [EMAIL])
        self.assertEqual(message.subject, "Aktywuj konto w ZnajomUJ")
        self.assertTrue(link_from(message).startswith("/konto/aktywacja/"))

    def test_invalid_registration_sends_nothing(self):
        self.register(email="jan@gmail.com")
        self.assertEqual(mail.outbox, [])

    def test_email_does_not_contain_password(self):
        self.register()
        self.assertNotIn(PASSWORD, mail.outbox[0].body)

    def test_failed_sending_keeps_the_account_and_shows_warning(self):
        for error in (SMTPException("limit"), TimeoutError()):
            with self.subTest(error=error):
                User.objects.all().delete()
                with (
                    mock.patch("accounts.activation.send_mail", side_effect=error),
                    self.assertLogs("accounts.activation", level="ERROR"),
                ):
                    response = self.register()
                response = self.client.get(response.url)
                self.assertContains(response, "Nie udało się wysłać wiadomości z linkiem.")
                self.assertContains(response, f'href="{RESEND_URL}"')
                self.assertTrue(self.get_user().is_waiting_for_activation)


class ActivationViewTests(ActivationTestCase):
    def test_opening_the_link_does_not_activate_the_account(self):
        link = self.register_and_get_link()
        response = self.client.get(link)
        self.assertContains(response, "Aktywuj konto")
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertFalse(self.get_user().is_active)

    def test_confirmation_activates_the_account(self):
        link = self.register_and_get_link()
        response = self.client.post(link, follow=True)
        self.assertRedirects(response, LOGIN_URL)
        self.assertContains(response, "Konto zostało aktywowane.")
        user = self.get_user()
        self.assertTrue(user.is_active)
        self.assertIsNotNone(user.email_confirmed_at)

    def test_user_can_log_in_only_after_activation(self):
        link = self.register_and_get_link()
        self.assertFalse(self.client.login(email=EMAIL, password=PASSWORD))
        self.client.post(link)
        self.assertTrue(self.client.login(email=EMAIL, password=PASSWORD))

    def test_link_works_only_once(self):
        link = self.register_and_get_link()
        self.client.post(link)
        self.assertLinkInvalid(link)

    def test_link_does_not_unlock_a_blocked_account(self):
        link = self.register_and_get_link()
        self.client.post(link)
        user = self.get_user()
        user.is_active = False
        user.save()
        self.assertLinkInvalid(link)
        self.assertFalse(self.get_user().is_active)

    def test_link_expires(self):
        link = self.register_and_get_link()
        for age, works in ((timedelta(days=3, minutes=-1), True), (timedelta(days=3, minutes=1), False)):
            now = datetime.now() + age
            with (
                self.subTest(age=age),
                mock.patch.object(ActivationTokenGenerator, "_now", return_value=now),
            ):
                if works:
                    self.assertTemplateUsed(self.client.get(link), "accounts/activate.html")
                else:
                    self.assertLinkInvalid(link)
        self.assertFalse(self.get_user().is_active)

    def test_link_stops_working_after_email_change(self):
        link = self.register_and_get_link()
        User.objects.update(email="inny@student.uj.edu.pl")
        self.assertLinkInvalid(link)

    def test_link_does_not_work_for_another_account(self):
        link = self.register_and_get_link()
        self.register(email="ola@student.uj.edu.pl")
        other_link = link_from(mail.outbox[-1])
        uid = link.split("/")[3]
        other_token = other_link.split("/")[4]
        self.assertLinkInvalid(reverse("accounts:activate", args=[uid, other_token]))

    def test_malformed_links_are_invalid(self):
        link = self.register_and_get_link()
        uid, token = link.split("/")[3:5]
        password_reset_token = default_token_generator.make_token(self.get_user())
        for args in ((uid, "zly-token"), ("!!!", token), ("OTk5OTk5", token), (uid, password_reset_token)):
            with self.subTest(args=args):
                self.assertLinkInvalid(reverse("accounts:activate", args=args))
        self.assertFalse(self.get_user().is_active)


class ActivationResendTests(ActivationTestCase):
    def resend(self, email=EMAIL):
        return self.client.post(RESEND_URL, {"email": email}, follow=True)

    def test_page_is_available_at_polish_url(self):
        self.assertEqual(RESEND_URL, "/konto/aktywacja/")
        self.assertContains(self.client.get(RESEND_URL), 'name="email"')

    def test_new_link_activates_the_account(self):
        self.register()
        self.resend(email="  JAN@Student.UJ.edu.pl ")
        self.assertEqual(len(mail.outbox), 2)
        self.client.post(link_from(mail.outbox[1]))
        self.assertTrue(self.get_user().is_active)

    def test_response_does_not_reveal_whether_account_exists(self):
        User.objects.create_user(email="czeka@student.uj.edu.pl", password=PASSWORD)
        User.objects.create_user(email="aktywne@student.uj.edu.pl", password=PASSWORD, is_active=True)
        blocked = User.objects.create_user(
            email="blokada@student.uj.edu.pl", password=PASSWORD, is_active=True
        )
        blocked.is_active = False
        blocked.save()

        for name, sent in (("czeka", 1), ("aktywne", 0), ("blokada", 0), ("nieznane", 0)):
            with self.subTest(account=name):
                mail.outbox.clear()
                response = self.resend(email=f"{name}@student.uj.edu.pl")
                self.assertRedirects(response, LOGIN_URL)
                self.assertContains(response, "Jeśli konto z tym adresem czeka na aktywację")
                self.assertEqual(len(mail.outbox), sent)

    def test_failed_sending_shows_the_same_message(self):
        self.register()
        with (
            mock.patch("accounts.activation.send_mail", side_effect=SMTPException),
            self.assertLogs("accounts.activation", level="ERROR"),
        ):
            response = self.resend()
        self.assertContains(response, "Jeśli konto z tym adresem czeka na aktywację")

    def test_invalid_email_shows_error(self):
        response = self.client.post(RESEND_URL, {"email": "to-nie-adres"})
        self.assertContains(response, "is-invalid")
        self.assertEqual(mail.outbox, [])

    def test_logged_in_user_is_redirected_to_home(self):
        user = User.objects.create_user(email=EMAIL, password=PASSWORD, is_active=True)
        self.client.force_login(user)
        self.assertRedirects(self.client.get(RESEND_URL), reverse("core:home"))

    def test_login_page_links_to_resend(self):
        self.assertContains(self.client.get(LOGIN_URL), f'href="{RESEND_URL}"')


class EmailConfirmedAtTests(TestCase):
    def test_account_activated_by_administrator_counts_as_confirmed(self):
        for update_fields in (None, ["is_active"]):
            with self.subTest(update_fields=update_fields):
                User.objects.all().delete()
                user = User.objects.create_user(email=EMAIL, password=PASSWORD)
                self.assertIsNone(user.email_confirmed_at)
                user.is_active = True
                user.save(update_fields=update_fields)
                user.refresh_from_db()
                self.assertIsNotNone(user.email_confirmed_at)

    def test_migration_marks_only_active_accounts(self):
        active = User.objects.create_superuser(email="admin@student.uj.edu.pl", password=PASSWORD)
        waiting = User.objects.create_user(email=EMAIL, password=PASSWORD)
        User.objects.update(email_confirmed_at=None)
        migration = import_module("accounts.migrations.0002_email_confirmed_at")
        migration.mark_active_accounts_as_confirmed(apps, None)
        active.refresh_from_db()
        waiting.refresh_from_db()
        self.assertEqual(active.email_confirmed_at, active.date_joined)
        self.assertIsNone(waiting.email_confirmed_at)
