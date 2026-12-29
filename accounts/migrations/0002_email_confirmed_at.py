from django.db import migrations, models


def mark_active_accounts_as_confirmed(apps, schema_editor):
    # Konta aktywne przed tą zmianą nie czekają na potwierdzenie adresu e-mail.
    User = apps.get_model("accounts", "User")
    User.objects.filter(is_active=True, email_confirmed_at=None).update(
        email_confirmed_at=models.F("date_joined")
    )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="email_confirmed_at",
            field=models.DateTimeField(
                blank=True,
                help_text="Data kliknięcia linku aktywacyjnego albo aktywacji przez administratora.",
                null=True,
                verbose_name="potwierdzenie adresu e-mail",
            ),
        ),
        migrations.RunPython(mark_active_accounts_as_confirmed, migrations.RunPython.noop),
    ]
