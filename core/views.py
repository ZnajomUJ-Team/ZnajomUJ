from functools import wraps

from django.conf import settings
from django.http import Http404
from django.shortcuts import render


def home(request):
    return render(request, "core/home.html")


# ---------------------------------------------------------------------------
# Screen mockups (static pages with sample data, nothing is saved).
# They are served only when DEBUG is on, so they never show up in production.
# ---------------------------------------------------------------------------

MOCKUP_SCREENS = [
    {"name": "core:mockup_edition", "label": "Edycja", "task": "T22"},
    {"name": "core:mockup_signup", "label": "Zapis", "task": "T31"},
    {"name": "core:mockup_questionnaire", "label": "Kwestionariusz", "task": "T32"},
    {"name": "core:mockup_result", "label": "Wynik", "task": "T46"},
    {"name": "core:mockup_result_none", "label": "Brak pary", "task": "T47"},
    {"name": "core:mockup_survey", "label": "Ankieta", "task": "T57"},
]


def mockup_only(view):
    """Allow a mockup view only in development."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not settings.DEBUG:
            raise Http404
        return view(request, *args, **kwargs)

    return wrapper


def _render_mockup(request, template, **context):
    context["mockup_screens"] = MOCKUP_SCREENS
    return render(request, f"core/mockups/{template}", context)


@mockup_only
def mockup_index(request):
    return _render_mockup(request, "index.html")


@mockup_only
def mockup_edition(request):
    edition = {
        "name": "Edycja wiosenna 2027",
        "participants": 126,
        "steps": [
            {"label": "Zapisy i kwestionariusz", "date": "11.01 – 25.01", "state": "current"},
            {"label": "Dobieranie par", "date": "26.01 – 28.01", "state": "upcoming"},
            {"label": "Ogłoszenie par", "date": "29.01", "state": "upcoming"},
            {"label": "Czat i spotkania", "date": "29.01 – 12.02", "state": "upcoming"},
            {"label": "Ankieta po edycji", "date": "13.02 – 20.02", "state": "upcoming"},
        ],
        "faq": [
            {
                "question": "Kto może wziąć udział?",
                "answer": "Każdy student UJ z aktywnym kontem założonym na uczelniany adres e-mail.",
            },
            {
                "question": "Co dzieje się z moimi odpowiedziami?",
                "answer": "Służą tylko do dobrania pary w tej edycji. Parze pokażemy wyłącznie to, co Was łączy.",
            },
            {
                "question": "Czy muszę się spotkać z parą?",
                "answer": "Nie. Spotkanie jest zaproszeniem, a nie obowiązkiem. Możesz też zrezygnować z czatu.",
            },
        ],
    }
    return _render_mockup(request, "edition.html", edition=edition)


@mockup_only
def mockup_signup(request):
    return _render_mockup(request, "signup.html", edition_name="Edycja wiosenna 2027")


@mockup_only
def mockup_questionnaire(request):
    return _render_mockup(
        request,
        "questionnaire.html",
        current=3,
        total=8,
        question="Jak najchętniej spędzasz wolny czas?",
        hint="Napisz własnymi słowami, 1–3 zdania wystarczą.",
        max_length=500,
    )


@mockup_only
def mockup_questionnaire_closed(request):
    return _render_mockup(
        request,
        "questionnaire_closed.html",
        current=5,
        total=8,
        question="Jak lubisz umawiać się na wspólne wyjście po zajęciach?",
        choices=[
            "Lubię mieć ustalony termin kilka dni wcześniej.",
            "Najlepsze są wyjścia z marszu: ktoś rzuca pomysł i idziemy.",
            "Wolę, żeby ktoś inny zaplanował, a ja się dołączę.",
        ],
    )


@mockup_only
def mockup_result(request):
    match = {
        "name": "Marta",
        "initial": "M",
        "common": [
            "Obie lubicie spędzać wolny czas na szlakach.",
            "Wolicie plany ustalone z kilkudniowym wyprzedzeniem.",
            "Obie chętnie zaczynacie rozmowę od wspólnych zajęć.",
        ],
        "starter": "Zapytaj Martę, jaki szlak w górach polecałaby na pierwszy wspólny wypad.",
    }
    return _render_mockup(request, "result.html", match=match)


@mockup_only
def mockup_result_none(request):
    return _render_mockup(request, "result_none.html")


@mockup_only
def mockup_survey(request):
    return _render_mockup(
        request,
        "survey.html",
        scale=[
            (1, "Wcale"),
            (2, "Raczej nie"),
            (3, "Trudno powiedzieć"),
            (4, "Raczej tak"),
            (5, "Zdecydowanie tak"),
        ],
    )
