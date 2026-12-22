from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_not_required
from django.shortcuts import redirect, render, resolve_url
from django.utils.decorators import method_decorator

from .forms import LoginForm, RegistrationForm


def register(request):
    # Zalogowany użytkownik ma już konto, więc nie pokazujemy mu formularza.
    if request.user.is_authenticated:
        return redirect("core:home")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("accounts:registration_done")
    else:
        form = RegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def registration_done(request):
    return render(request, "accounts/registration_done.html")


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
