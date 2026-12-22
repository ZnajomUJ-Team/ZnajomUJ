from django.core.exceptions import ValidationError
from django.db import models


class Edition(models.Model):
    """One edition of ZnajomUJ with its key dates."""

    name = models.CharField("nazwa", max_length=100, unique=True)
    signup_start = models.DateTimeField("początek zapisów")
    signup_end = models.DateTimeField(
        "koniec zapisów",
        help_text="Do tej chwili można się zapisać i wypełnić kwestionariusz.",
    )
    results_at = models.DateTimeField("ogłoszenie wyników")
    end_at = models.DateTimeField(
        "koniec edycji",
        help_text="Koniec czatu. Tego dnia dane osobowe z edycji są usuwane.",
    )

    class Meta:
        ordering = ["-signup_start"]
        verbose_name = "edycja"
        verbose_name_plural = "edycje"

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        dates = [self.signup_start, self.signup_end, self.results_at, self.end_at]
        if None in dates:
            return
        if self.signup_end <= self.signup_start:
            raise ValidationError(
                {"signup_end": "Koniec zapisów musi być po ich początku."}
            )
        if self.results_at < self.signup_end:
            raise ValidationError(
                {"results_at": "Wyniki można ogłosić dopiero po zamknięciu zapisów."}
            )
        if self.end_at <= self.results_at:
            raise ValidationError(
                {"end_at": "Koniec edycji musi być po ogłoszeniu wyników."}
            )