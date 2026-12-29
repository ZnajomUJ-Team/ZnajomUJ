from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm

from .models import User, normalize_email


class RegistrationForm(BaseUserCreationForm):
    """Rejestracja uczestnika: uczelniany adres e-mail i hasło (US-01, RB-01)."""

    email = forms.EmailField(
        label="Adres e-mail",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    class Meta:
        model = User
        fields = ("email",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].help_text = (
            f"Tylko adres w domenie {settings.REGISTRATION_EMAIL_DOMAIN}."
        )

    def clean_email(self):
        email = normalize_email(self.cleaned_data["email"])
        domain = settings.REGISTRATION_EMAIL_DOMAIN.lower()

        # Dokładnie ta domena: bez subdomen i bez domen tylko podobnych z nazwy.
        if email.rpartition("@")[2] != domain:
            raise forms.ValidationError(
                f"Konto można założyć tylko adresem w domenie {domain}.",
                code="invalid_domain",
            )
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "Konto z tym adresem e-mail już istnieje.",
                code="duplicate_email",
            )
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        # Konto zostaje nieaktywne do potwierdzenia adresu e-mail (T14).
        user.is_active = False
        if commit:
            user.save()
        return user


class ActivationResendForm(forms.Form):
    """Prośba o ponowne wysłanie linku aktywacyjnego (T14)."""

    email = forms.EmailField(
        label="Adres e-mail",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )


class LoginForm(AuthenticationForm):
    """Logowanie adresem e-mail i hasłem (US-03).

    Pole nadal nazywa się "username", bo tego oczekuje Django; trafia do niego adres e-mail.
    """

    username = forms.EmailField(
        label="Adres e-mail",
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )

    error_messages = {
        # Ten sam komunikat dla złego hasła, nieistniejącego i nieaktywnego konta,
        # żeby nie zdradzać, czy dany adres jest zarejestrowany.
        "invalid_login": "Nieprawidłowy adres e-mail lub hasło.",
        "inactive": "Nieprawidłowy adres e-mail lub hasło.",
    }
