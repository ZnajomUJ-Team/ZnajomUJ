from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("rejestracja/", views.register, name="register"),
    path("rejestracja/gotowe/", views.registration_done, name="registration_done"),
    path("aktywacja/", views.activation_resend, name="activation_resend"),
    path("aktywacja/<uidb64>/<token>/", views.activate, name="activate"),
    path("logowanie/", views.LoginView.as_view(), name="login"),
    path("wyloguj/", views.LogoutView.as_view(), name="logout"),
]
