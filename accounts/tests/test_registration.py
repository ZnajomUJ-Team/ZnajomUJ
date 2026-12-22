from django.conf import settings
from django.contrib.auth import SESSION_KEY, authenticate, get_user_model
from django.core.exceptions import FieldDoesNotExist
from django.db import IntegrityError
from django.shortcuts import resolve_url
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.forms import RegistrationForm
from accounts.models import User

PASSWORD = "Bezpieczne-haslo-123"


class UserModelTests(TestCase):
    def test_project_uses_custom_user_model(self):
        self.assertIs(get_user_model(), User)

    def test_user_has_no_username_field(self):
        with self.assertRaises(FieldDoesNotExist):
            User._meta.get_field("username")

    def test_create_user(self):
        user = User.objects.create_user(email="jan.kowalski@student.uj.edu.pl", password=PASSWORD)
        self.assertEqual(user.email, "jan.kowalski@student.uj.edu.pl")
        self.assertEqual(user.get_username(), user.email)
        self.assertEqual(str(user), user.email)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_new_user_is_inactive_until_email_confirmed(self):
        user = User.objects.create_user(email="jan@student.uj.edu.pl", password=PASSWORD)
        self.assertFalse(user.is_active)

    def test_email_is_lowercased_and_trimmed(self):
        user = User.objects.create_user(email="  Jan.Kowalski@STUDENT.UJ.EDU.PL ", password=PASSWORD)
        self.assertEqual(user.email, "jan.kowalski@student.uj.edu.pl")

    def test_email_is_required(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password=PASSWORD)

    def test_email_is_unique_regardless_of_case(self):
        User.objects.create_user(email="jan@student.uj.edu.pl", password=PASSWORD)
        with self.assertRaises(IntegrityError):
            User.objects.create_user(email="JAN@student.uj.edu.pl", password=PASSWORD)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(email="admin@student.uj.edu.pl", password=PASSWORD)
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_active)

    def test_superuser_must_have_flags(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@student.uj.edu.pl", password=PASSWORD, is_superuser=False
            )
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@student.uj.edu.pl", password=PASSWORD, is_staff=False
            )


class PasswordHashingTests(TestCase):
    def test_password_is_hashed_with_argon2(self):
        user = User.objects.create_user(email="jan@student.uj.edu.pl", password=PASSWORD)
        self.assertTrue(user.password.startswith("argon2$"))
        self.assertNotIn(PASSWORD, user.password)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.check_password("zle-haslo"))


class EmailLoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="jan@student.uj.edu.pl", password=PASSWORD, is_active=True
        )

    def test_authenticate_with_email(self):
        self.assertEqual(authenticate(email="jan@student.uj.edu.pl", password=PASSWORD), self.user)

    def test_authenticate_is_case_insensitive(self):
        self.assertEqual(authenticate(email="JAN@Student.UJ.edu.pl", password=PASSWORD), self.user)

    def test_wrong_password_is_rejected(self):
        self.assertIsNone(authenticate(email="jan@student.uj.edu.pl", password="zle-haslo"))

    def test_inactive_user_cannot_log_in(self):
        self.user.is_active = False
        self.user.save()
        self.assertIsNone(authenticate(email="jan@student.uj.edu.pl", password=PASSWORD))

    def test_client_login_with_email(self):
        self.assertTrue(self.client.login(email="jan@student.uj.edu.pl", password=PASSWORD))


class UserAdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(email="admin@student.uj.edu.pl", password=PASSWORD)
        self.client.force_login(self.admin)

    def test_changelist_page(self):
        response = self.client.get(reverse("admin:accounts_user_changelist"))
        self.assertEqual(response.status_code, 200)

    def test_add_page(self):
        response = self.client.get(reverse("admin:accounts_user_add"))
        self.assertEqual(response.status_code, 200)

    def test_change_page(self):
        response = self.client.get(reverse("admin:accounts_user_change", args=[self.admin.pk]))
        self.assertEqual(response.status_code, 200)


def registration_data(email="jan.kowalski@student.uj.edu.pl", password1=PASSWORD, password2=None):
    return {
        "email": email,
        "password1": password1,
        "password2": password1 if password2 is None else password2,
    }


class RegistrationFormTests(TestCase):
    def test_valid_form_creates_inactive_user(self):
        form = RegistrationForm(data=registration_data())
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.email, "jan.kowalski@student.uj.edu.pl")
        self.assertFalse(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_password_is_hashed_with_argon2(self):
        form = RegistrationForm(data=registration_data())
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertTrue(user.password.startswith("argon2$"))
        self.assertTrue(user.check_password(PASSWORD))

    def test_email_is_normalized(self):
        form = RegistrationForm(data=registration_data(email="  Jan.Kowalski@STUDENT.UJ.EDU.PL "))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().email, "jan.kowalski@student.uj.edu.pl")

    def test_other_domains_are_rejected(self):
        for email in [
            "jan@gmail.com",
            "jan@uj.edu.pl",
            "jan@doctoral.uj.edu.pl",
            "jan@wmi.student.uj.edu.pl",
            "jan@student.uj.edu.pl.example.com",
            "jan@notstudent.uj.edu.pl",
        ]:
            with self.subTest(email=email):
                form = RegistrationForm(data=registration_data(email=email))
                self.assertFalse(form.is_valid())
                self.assertTrue(form.has_error("email", code="invalid_domain"))

    def test_invalid_email_is_rejected(self):
        form = RegistrationForm(data=registration_data(email="to-nie-jest-adres"))
        self.assertFalse(form.is_valid())
        self.assertTrue(form.has_error("email", code="invalid"))

    def test_existing_email_is_rejected_regardless_of_case(self):
        User.objects.create_user(email="jan.kowalski@student.uj.edu.pl", password=PASSWORD)
        form = RegistrationForm(data=registration_data(email="Jan.Kowalski@Student.UJ.edu.pl"))
        self.assertFalse(form.is_valid())
        self.assertTrue(form.has_error("email", code="duplicate_email"))

    def test_passwords_must_match(self):
        form = RegistrationForm(data=registration_data(password2="Inne-haslo-456"))
        self.assertFalse(form.is_valid())
        self.assertTrue(form.has_error("password2", code="password_mismatch"))

    def test_weak_passwords_are_rejected(self):
        for password in ["krotkie", "12345678901", "password123"]:
            with self.subTest(password=password):
                form = RegistrationForm(data=registration_data(password1=password))
                self.assertFalse(form.is_valid())
                self.assertTrue(form.has_error("password2"))

    @override_settings(REGISTRATION_EMAIL_DOMAIN="example.com")
    def test_domain_comes_from_settings(self):
        self.assertTrue(RegistrationForm(data=registration_data(email="jan@example.com")).is_valid())
        self.assertFalse(RegistrationForm(data=registration_data()).is_valid())


class RegistrationViewTests(TestCase):
    url = reverse("accounts:register")

    def test_page_is_available_at_polish_url(self):
        self.assertEqual(self.url, "/konto/rejestracja/")

    def test_get_shows_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/register.html")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, 'name="email"')
        self.assertContains(response, 'name="password1"')
        self.assertContains(response, 'name="password2"')
        self.assertContains(response, "csrfmiddlewaretoken")

    def test_valid_post_creates_inactive_user_and_redirects(self):
        response = self.client.post(self.url, registration_data())
        self.assertRedirects(response, reverse("accounts:registration_done"))
        user = User.objects.get(email="jan.kowalski@student.uj.edu.pl")
        self.assertFalse(user.is_active)
        # Konto nieaktywne do potwierdzenia e-maila, więc logowanie się nie uda.
        self.assertFalse(
            self.client.login(email="jan.kowalski@student.uj.edu.pl", password=PASSWORD)
        )

    def test_invalid_post_shows_errors_and_creates_no_user(self):
        response = self.client.post(self.url, registration_data(email="jan@gmail.com"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Konto można założyć tylko adresem w domenie student.uj.edu.pl.")
        self.assertContains(response, "is-invalid")
        self.assertFalse(User.objects.exists())

    def test_password_is_not_sent_back_after_error(self):
        response = self.client.post(self.url, registration_data(email="jan@gmail.com"))
        self.assertNotContains(response, PASSWORD)

    def test_logged_in_user_is_redirected_to_home(self):
        user = User.objects.create_user(
            email="jan@student.uj.edu.pl", password=PASSWORD, is_active=True
        )
        self.client.force_login(user)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("core:home"))

    def test_registration_done_page(self):
        response = self.client.get(reverse("accounts:registration_done"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/registration_done.html")
        self.assertContains(response, "link aktywacyjny")

    def test_navbar_links_to_registration(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, f'href="{self.url}"')

    def test_registration_pages_link_to_login(self):
        login_url = reverse("accounts:login")
        for url in [self.url, reverse("accounts:registration_done")]:
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), f'href="{login_url}"')


class LoginViewTests(TestCase):
    url = reverse("accounts:login")

    def setUp(self):
        self.user = User.objects.create_user(
            email="jan@student.uj.edu.pl", password=PASSWORD, is_active=True
        )

    def login(self, email="jan@student.uj.edu.pl", password=PASSWORD, **extra):
        return self.client.post(self.url, {"username": email, "password": password, **extra})

    def assertLoggedIn(self, user):
        self.assertEqual(self.client.session.get(SESSION_KEY), str(user.pk))

    def assertNotLoggedIn(self):
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_page_is_available_at_polish_url(self):
        self.assertEqual(self.url, "/konto/logowanie/")

    def test_login_url_setting_points_to_login_page(self):
        self.assertEqual(resolve_url(settings.LOGIN_URL), self.url)

    def test_get_shows_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, 'type="email"')
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertContains(response, f'href="{reverse("accounts:register")}"')

    def test_valid_login_redirects_to_home(self):
        response = self.login()
        self.assertRedirects(response, reverse("core:home"))
        self.assertLoggedIn(self.user)

    def test_login_is_case_insensitive(self):
        response = self.login(email="  JAN@Student.UJ.edu.pl ")
        self.assertRedirects(response, reverse("core:home"))
        self.assertLoggedIn(self.user)

    def test_wrong_password_shows_error(self):
        response = self.login(password="zle-haslo")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nieprawidłowy adres e-mail lub hasło.")
        self.assertNotLoggedIn()

    def test_unknown_email_shows_the_same_error(self):
        response = self.login(email="nikt@student.uj.edu.pl")
        self.assertContains(response, "Nieprawidłowy adres e-mail lub hasło.")
        self.assertNotLoggedIn()

    def test_inactive_user_cannot_log_in(self):
        self.user.is_active = False
        self.user.save()
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nieprawidłowy adres e-mail lub hasło.")
        self.assertNotLoggedIn()

    def test_password_is_not_sent_back_after_error(self):
        response = self.login(password="zle-haslo")
        self.assertNotContains(response, "zle-haslo")

    def test_redirects_to_next_after_login(self):
        next_url = reverse("accounts:registration_done")
        response = self.login(next=next_url)
        self.assertRedirects(response, next_url)

    def test_next_is_kept_in_form(self):
        next_url = reverse("accounts:registration_done")
        response = self.client.get(self.url, {"next": next_url})
        self.assertContains(response, f'name="next" value="{next_url}"')

    def test_external_next_is_ignored(self):
        response = self.login(next="https://example.com/")
        self.assertRedirects(response, reverse("core:home"))

    def test_logged_in_user_is_redirected_to_home(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("core:home"))

    def test_logged_in_user_with_next_to_login_page_is_redirected_to_home(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url, {"next": self.url})
        self.assertRedirects(response, reverse("core:home"))


class LogoutViewTests(TestCase):
    url = reverse("accounts:logout")

    def setUp(self):
        self.user = User.objects.create_user(
            email="jan@student.uj.edu.pl", password=PASSWORD, is_active=True
        )
        self.client.force_login(self.user)

    def test_page_is_available_at_polish_url(self):
        self.assertEqual(self.url, "/konto/wyloguj/")

    def test_get_is_not_allowed(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)
        self.assertIn(SESSION_KEY, self.client.session)

    def test_post_logs_out_and_redirects_to_home(self):
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse("core:home"))
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_message_is_shown_after_logout(self):
        response = self.client.post(self.url, follow=True)
        self.assertContains(response, "Wylogowano.")

    def test_next_is_ignored(self):
        for next_url in [self.url, reverse("accounts:register"), "https://example.com/"]:
            with self.subTest(next=next_url):
                self.client.force_login(self.user)
                response = self.client.post(self.url, {"next": next_url})
                self.assertRedirects(response, reverse("core:home"))

    def test_post_without_csrf_token_is_rejected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(self.url)
        self.assertEqual(response.status_code, 403)
        self.assertIn(SESSION_KEY, client.session)


class NavbarTests(TestCase):
    def test_guest_sees_login_and_registration_links(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, f'href="{reverse("accounts:login")}"')
        self.assertContains(response, f'href="{reverse("accounts:register")}"')
        self.assertNotContains(response, reverse("accounts:logout"))

    def test_logged_in_user_sees_email_and_logout_button(self):
        user = User.objects.create_user(
            email="jan@student.uj.edu.pl", password=PASSWORD, is_active=True
        )
        self.client.force_login(user)
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "jan@student.uj.edu.pl")
        self.assertContains(response, f'action="{reverse("accounts:logout")}"')
        self.assertContains(response, "Wyloguj się")
        self.assertNotContains(response, f'href="{reverse("accounts:login")}"')
        self.assertNotContains(response, f'href="{reverse("accounts:register")}"')
