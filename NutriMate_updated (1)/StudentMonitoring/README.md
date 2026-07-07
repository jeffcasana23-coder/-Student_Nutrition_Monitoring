# NutriMate — Student Nutrition Monitoring

Web-based student nutrition monitoring and guidance support system with smart health tracking and personalized dietary recommendations.

## Requirements

- Python 3.10+
- pip

Optional: `face_recognition` (needs cmake + dlib) for higher-accuracy face login.
Face login/register works out of the box without it — `ai_services/services/face_service.py`
automatically falls back to a lightweight built-in matcher when the package isn't installed.

## Installation

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

pip install -r requirements.txt
python manage.py migrate
python manage.py manage_seed_data
python manage.py runserver
```

Open http://127.0.0.1:8000/

## Seed accounts

| Role | Username | Password |
|------|----------|----------|
| Student | student1 | student123 |
| Student | student2 | student123 |
| Counselor | counselor1 | counselor123 |
| Admin | admin1 | admin123 |

## Database

SQLite is used by default. For PostgreSQL, either:

- set a `DATABASE_URL` environment variable (e.g. `postgres://user:pass@host:5432/nutrimate`), or
- uncomment the PostgreSQL block in `studentnutrition/settings.py` and set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`.

## Development

```bash
python manage.py check
python manage.py test
```

Password reset emails print to the console in development (`EMAIL_BACKEND = console`).

## Deployment

The app ships with `gunicorn`, `whitenoise` (static files), and a `Procfile` for
PaaS hosts like Render, Railway, or Heroku.

1. Copy `.env.example` to `.env` (or set the same variables in your host's dashboard).
   At minimum, set a real `SECRET_KEY`, `DEBUG=False`, and `ALLOWED_HOSTS`.
2. Register your own reCAPTCHA keys at https://www.google.com/recaptcha/admin —
   the keys baked into `settings.py` are Google's public test keys and always
   pass, so they give no real bot protection.
3. Install dependencies and collect static files:
   ```bash
   pip install -r requirements.txt
   python manage.py collectstatic --noinput
   python manage.py migrate
   ```
4. Run with a production server: `gunicorn studentnutrition.wsgi:application`.

Notes:

- The health-device "Bluetooth" sync is fully simulated server-side — no
  hardware, browser permissions, or HTTPS are required for it to work.
- Face login/register use the browser's camera (`getUserMedia`), which browsers
  only allow on `localhost` or over **HTTPS**. Deploy behind HTTPS (most PaaS
  hosts provide this by default) or face login will not be able to access the
  camera on a plain HTTP domain.
- Django's built-in admin now lives at `/django-admin/` instead of `/admin/`,
  since `/admin/` is the app's own Admin Dashboard.
