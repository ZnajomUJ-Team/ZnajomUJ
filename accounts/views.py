from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_not_required
from django.shortcuts import redirect, render, resolve_url
from django.utils.decorators import method_decorator

from .activation import get_user_for_activation, send_activation_email
from .forms import ActivationResendForm, LoginForm, RegistrationForm
from .models import User, normalize_email


def register(request):
    # Zalogowany użytkownik ma już konto, więc nie pokazujemy mu formularza.
    if request.user.is_authenticated:
        return redirect("core:home")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            if not send_activation_email(request, user):
                messages.warning(
                    request,
                    "Nie udało się wysłać wiadomości z linkiem. Poproś o nowy link za kilka minut.",
                )
            return redirect("accounts:registration_done")
    else:
        form = RegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def registration_done(request):
    return render(request, "accounts/registration_done.html")


def activate(request, uidb64, token):
    """Strona z linku aktywacyjnego. Samo otwarcie linku nie aktywuje konta."""
    user = get_user_for_activation(uidb64, token)
    if user is None:
        return render(request, "accounts/activation_invalid.html")

    if request.method == "POST":
        user.activate()
        messages.success(request, "Konto zostało aktywowane. Możesz się zalogować.")
        return redirect("accounts:login")

    return render(request, "accounts/activate.html", {"account": user})


def activation_resend(request):
    if request.user.is_authenticated:
        return redirect("core:home")

    if request.method == "POST":
        form = ActivationResendForm(request.POST)
        if form.is_valid():
            user = User.objects.filter(email=normalize_email(form.cleaned_data["email"])).first()
            if user is not None and user.is_waiting_for_activation:
                send_activation_email(request, user)
            # Ten sam komunikat w każdym przypadku, żeby nie zdradzać,
            # czy dany adres jest zarejestrowany.
            messages.info(
                request,
                "Jeśli konto z tym adresem czeka na aktywację, wysłaliśmy nowy link. "
                "Sprawdź też folder ze spamem.",
            )
            return redirect("accounts:login")
    else:
        form = ActivationResendForm()

    return render(request, "accounts/activation_resend.html", {"form": form})


@method_decorator(login_not_required, name="dispatch")
class LoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm

    def dispatch(self, request, *args, **kwargs):
        # Zalogowany użytkownik zawsze trafia na stronę główną. Nie korzystamy z
        # redirect_authenticated_user, bo przy next=/konto/logowanie/ kończy się błędem.
        if request.user.is_authenticated:
            return redirect("core:home")
        return super().dispatch(request, *args, **kwargs)


class LogoutView(auth_views.LogoutView):
    """Wylogowanie wyłącznie żądaniem POST z tokenem CSRF."""

    def get_success_url(self):
        # Zawsze na stronę główną, niezależnie od parametru next.
        return resolve_url(settings.LOGOUT_REDIRECT_URL)

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.success(request, "Wylogowano.")
        return response
