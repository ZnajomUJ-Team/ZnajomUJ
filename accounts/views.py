from django.shortcuts import redirect, render

from .forms import RegistrationForm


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
