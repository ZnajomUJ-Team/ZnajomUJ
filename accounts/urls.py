from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("rejestracja/", views.register, name="register"),
    path("rejestracja/gotowe/", views.registration_done, name="registration_done"),
]
