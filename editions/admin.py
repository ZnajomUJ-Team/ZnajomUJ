from django.contrib import admin

from .models import Edition


@admin.register(Edition)
class EditionAdmin(admin.ModelAdmin):
    list_display = ("name", "signup_start", "signup_end", "results_at", "end_at")
    search_fields = ("name",)