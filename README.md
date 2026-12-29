# ZnajomUJ

ZnajomUJ brings students at Jagiellonian University together through events that match participants in pairs. Each participant fills out a survey, which is used alongside their preferences to find a match. A built-in chat gives each pair a place to get to know each other.

*Work in progress.*

## Tech stack

- **Python** 3.13
- **Django** 5.2
- **PostgreSQL** 17
- **Docker Compose**

## Getting started

Requires Git and Docker with Compose.

```sh
git clone https://github.com/ZnajomUJ-Team/ZnajomUJ.git
cd ZnajomUJ
cp .env.example .env
```

Set `SECRET_KEY` in `.env`, then start the app:

```sh
docker compose up -d --build
docker compose exec web python manage.py migrate
```

Open [http://localhost:8000/](http://localhost:8000/).

For access to `/admin/`, create an administrator account:

```sh
docker compose exec web python manage.py createsuperuser
```

To stop the development environment without deleting database data:

```sh
docker compose down
```

## Tests

With `.env` configured, run all Django and matching tests with pytest.

```sh
docker compose run --rm --build test
```

After the first run, you can skip `--build` unless the Dockerfile or dependencies change.

To run tests for a specific module, pass its directory to pytest.

```sh
docker compose run --rm test python -m pytest matching/
```

## Accounts

- The project uses a custom user model, `accounts.User` (`AUTH_USER_MODEL`). Always refer to it with
  `get_user_model()` or `settings.AUTH_USER_MODEL`, never `django.contrib.auth.models.User`.
- Users log in with their e-mail address (case-insensitive); there is no username.
- Passwords are hashed with Argon2.
- New accounts are inactive until the e-mail address is confirmed. Superusers are active.
- After registration the user gets an activation link, valid for 3 days (`PASSWORD_RESET_TIMEOUT`). Locally e-mails
  are not sent but printed to the console: `docker compose logs web`.
- A new link can be requested at [http://localhost:8000/konto/aktywacja/](http://localhost:8000/konto/aktywacja/).
- `email_confirmed_at` tells an account waiting for activation (empty) from one blocked by an administrator (set).
  To block an account, clear `is_active`; an activation link will not unlock it.
- `createsuperuser` asks for an e-mail address instead of a username.
- Registration is available at [http://localhost:8000/konto/rejestracja/](http://localhost:8000/konto/rejestracja/).
  Only addresses in the domain set in `REGISTRATION_EMAIL_DOMAIN` (`student.uj.edu.pl`) are accepted.
- Login is available at [http://localhost:8000/konto/logowanie/](http://localhost:8000/konto/logowanie/).
  Logout works only with a POST request (the "Wyloguj się" button in the navbar).

If you ran `migrate` before the custom user model was added, reset your local database once:

```sh
docker compose down -v
docker compose up -d --build
docker compose exec web python manage.py migrate
```

## Templates and static files

- Project-wide templates live in `templates/` (`base.html`, `partials/`).
  App-specific templates live in `<app>/templates/<app>/`.
- Every page extends `base.html`. Available blocks: `title`, `extra_head`, `content`, `extra_js`.
- Static files live in `static/` (site styles in `static/css/site.css`). Use `{% static %}` in templates.
- Bootstrap 5 and HTMX are loaded from a CDN.
- Brand colours are CSS variables at the top of `static/css/site.css`.

## Authors

- [Julia Łapiuk](https://github.com/LapiukJulia)
- [Alicja Grzegorek](https://github.com/alicjagrzegorek)
- [Seweryn Olejnik](https://github.com/KinjeloS)
- [Jakub Karczyński](https://github.com/Kuba-kr)

## License

TBD.

