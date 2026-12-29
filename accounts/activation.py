"""Potwierdzanie adresu e-mail linkiem aktywacyjnym (T14, US-02)."""

import logging
from datetime import timedelta
from smtplib import SMTPException

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .models import User

logger = logging.getLogger(__name__)


class ActivationTokenGenerator(PasswordResetTokenGenerator):
    """Token ważny do potwierdzenia adresu, nie dłużej niż PASSWORD_RESET_TIMEOUT."""

    # Własna sól: tokenu aktywacyjnego nie da się użyć do resetu hasła i odwrotnie.
    key_salt = "accounts.activation.ActivationTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        # Potwierdzenie lub zmiana adresu e-mail unieważnia wysłane wcześniej linki.
        return f"{user.pk}{user.email}{user.email_confirmed_at}{timestamp}"


activation_token = ActivationTokenGenerator()


def get_user_for_activation(uidb64, token):
    """Return the user the link was sent to, or None if the link cannot be used."""
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (ValueError, OverflowError, User.DoesNotExist):
        return None
    if user.is_waiting_for_activation and activation_token.check_token(user, token):
        return user
    return None


def send_activation_email(request, user):
    """Send the activation link. Return False if the message could not be sent."""
    path = reverse(
        "accounts:activate",
        kwargs={
            "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
            "token": activation_token.make_token(user),
        },
    )
    context = {
        "activation_url": request.build_absolute_uri(path),
        "expires_at": timezone.now() + timedelta(seconds=settings.PASSWORD_RESET_TIMEOUT),
    }
    try:
        send_mail(
            subject="Aktywuj konto w ZnajomUJ",
            message=render_to_string("accounts/email/activation.txt", context),
            from_email=None,  # DEFAULT_FROM_EMAIL
            recipient_list=[user.email],
        )
    except (SMTPException, OSError):
        # Awaria poczty nie przerywa działania aplikacji (NF-20).
        logger.exception("Nie udało się wysłać linku aktywacyjnego (użytkownik %s).", user.pk)
        return False
    return True
