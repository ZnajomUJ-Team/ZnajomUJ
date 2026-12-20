from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    # Screen mockups with sample data (development only, see views.mockup_only).
    path("makiety/", views.mockup_index, name="mockup_index"),
    path("makiety/edycja/", views.mockup_edition, name="mockup_edition"),
    path("makiety/zapis/", views.mockup_signup, name="mockup_signup"),
    path("makiety/kwestionariusz/", views.mockup_questionnaire, name="mockup_questionnaire"),
    path(
        "makiety/kwestionariusz/pytanie-zamkniete/",
        views.mockup_questionnaire_closed,
        name="mockup_questionnaire_closed",
    ),
    path("makiety/wynik/", views.mockup_result, name="mockup_result"),
    path("makiety/wynik/brak-pary/", views.mockup_result_none, name="mockup_result_none"),
    path("makiety/ankieta/", views.mockup_survey, name="mockup_survey"),
]
