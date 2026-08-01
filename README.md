# FreeRealEstate — Portfolio Demo

[![CI](https://github.com/Davon-Rolage/FreeRealEstate/actions/workflows/test.yml/badge.svg)](https://github.com/Davon-Rolage/FreeRealEstate/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/license-PolyForm%20Noncommercial%201.0.0-blue)](LICENSE)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Django](https://img.shields.io/badge/django-5.2-green)

> **Portfolio Notice**: This is a sanitized demonstration version of a production real estate platform. All proprietary branding, real customer data, and production secrets have been removed or anonymized. Property data is fictional demo data. This repository is intended for portfolio and educational purposes only. See [PORTFOLIO_NOTICE.md](PORTFOLIO_NOTICE.md).

> **Live demo**: [property.nebularium.space](https://property.nebularium.space)

A full-stack real estate listing platform: property management, advanced search, agent verification, real-time messaging, notifications, and a companion React Native (Expo) mobile app.

## Screenshots

| Homepage | Property detail |
| --- | --- |
| ![Homepage](docs/screenshots/homepage.png) | ![Property detail](docs/screenshots/property-detail.png) |

## Features

### Core
- **User authentication** — email/username login, registration, password reset, optional Google OAuth (django-allauth)
- **Property listings** — rich CRUD with multi-step creation form, image galleries, watermarked image variants (ImageKit), features & amenities
- **Advanced search** — filter by location, price, property type, bedrooms, amenities; full-text search field
- **Agent management** — agent profiles, verification workflow with documents, agencies, specialties, commission rates
- **User dashboard** — personal stats, saved favorites with notes & price-change alerts, saved searches
- **Messaging** — real-time chat between users and agents via WebSockets (Django Channels)
- **Favorites** — save, note, and get alerts on favorite properties
- **Notifications** — in-app + email notifications, Celery beat scheduled tasks (backups, sitemap, image optimization, session cleanup)
- **Reviews & ratings** — property and agent review system

### Advanced
- **REST API** — Django REST Framework endpoints for the mobile app
- **Multi-language (i18n)** — English, Русский, ไทย, 中文 with language switcher (gettext)
- **Image pipeline** — upload validation, optimization, watermarking, WebP variants, async processing via Celery
- **Sitemaps & SEO** — meta tags, structured data, generated sitemap
- **Security** — strict Content-Security-Policy (no inline scripts/styles), CSRF, clickjacking & XSS protections
- **Dockerized** — Postgres, Redis, Daphne (ASGI), Celery worker + beat, one-command startup

## Tech Stack

| Layer | Technology |
| --- | --- |
| Backend | Django 5.2, Django REST Framework, Django Channels (WebSockets), Daphne |
| Background jobs | Celery + Celery Beat, Redis |
| Database | PostgreSQL 15, Redis 7 |
| Frontend | Bootstrap 5.3.8, ES6+ vanilla JS (CSP-compliant), custom CSS |
| Images | Pillow, django-imagekit (thumbnails, watermark, WebP) |
| Mobile | React Native / Expo (in `mobile/`) |
| Infra | Docker Compose, nginx (production) |
| Testing | pytest, pytest-django, pytest-xdist, factory_boy, Faker |

## Project Structure

```
FreeRealEstate/
├── manage.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── apps/                        # Django apps
│   ├── accounts/               # User auth, profiles
│   ├── agents/                 # Agent profiles, verification
│   ├── core/                   # Home, contact, utils, seed command
│   ├── favorites/              # Favorites, notes, alerts
│   ├── listings/               # Properties, images, features
│   ├── messaging/              # Threads, real-time chat
│   ├── notifications/          # In-app + email notifications
│   └── search/                 # Advanced search
├── mobile/                      # React Native (Expo) companion app
├── templates/                   # Django templates (CSP-compliant)
├── static/                      # CSS, JS, images, favicon
├── locale/                      # gettext catalogs: en, ru, th, zh
├── tests/                       # pytest suite + translation tests
├── docs/                        # Guides, screenshots
├── nginx/                       # Production nginx config
└── utils/                       # Validators, cache helpers
```

## Quick Start (Docker — recommended)

Prerequisites: Docker + Docker Compose.

```bash
git clone https://github.com/Davon-Rolage/FreeRealEstate.git
cd FreeRealEstate

cp .env.example .env          # adjust SECRET_KEY / POSTGRES_PASSWORD

docker compose up -d --build
```

The web app starts at **http://localhost:15050** (Daphne/ASGI). The web service runs migrations and `collectstatic` on startup automatically; Postgres and Redis are started as dependencies; Celery worker and beat run alongside.

Seed the site with realistic demo data (10–50 fictional properties with real photos):

```bash
docker compose exec web python manage.py generate_fake_data --listings 20
```

Demo logins (seeded data only — everything is fictional):

- Superuser: `admin` / `admin` (email `admin@admin.com`)
- Any seeded user: `password123` (emails are printed by the command)

## Local Development (without Docker)

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# For bare runserver: set POSTGRES_HOST=localhost and REDIS_URL=redis://localhost:6379/0
# (you still need a running PostgreSQL + Redis, or use Docker for the data layer)

python manage.py migrate
python manage.py runserver     # http://127.0.0.1:8000
```

## Configuration

Key variables in `.env` — see [.env.example](.env.example) for the full list:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Django secret (generate a strong random one; no hardcoded fallback) |
| `DEBUG` | `True` for dev, `False` in production |
| `POSTGRES_DB/USER/PASSWORD/HOST/PORT` | Database connection (compose passes these to both Postgres and Django) |
| `REDIS_URL` | Redis for cache, Channels, Celery (`redis://redis:6379/0` inside Docker) |
| `SITE_URL` | Canonical site URL (required) |
| `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` / `CORS_ALLOWED_ORIGINS` | Host allowlists |
| `EMAIL_*` | SMTP (console backend by default in dev) |
| `GOOGLE_CLIENT_ID/SECRET` | Optional Google OAuth (empty = disabled) |

## Usage

- **Users**: register → browse & search → save favorites with notes → message agents → review properties
- **Agents**: register as agent → get verified → list properties with image galleries → respond to inquiries (real-time chat)
- **Admins**: Django admin at `/admin/` plus a custom admin site at `/fre-admin/` — manage users, verification, moderation, platform settings

## API Endpoints

REST API for the mobile app (Django REST Framework, token/session auth):

- `/api/auth/` — authentication
- `/api/listings/` — property listings CRUD
- `/api/agents/` — agent profiles
- `/api/search/` — advanced search
- `/api/messages/` — messaging

## Mobile App

The `mobile/` directory contains a React Native (Expo) companion app: browse and search properties, view listings, message agents. Point `EXPO_PUBLIC_API_URL` at the API (see `mobile/.env.example` and `mobile/docs/`).

## Testing

```bash
# Full suite (pytest)
python -m pytest

# Template CSP compliance (no inline JS/CSS allowed)
python -m pytest tests/test_csp_compliance.py

# Translation tests
python -m pytest tests/translations/
python manage.py compilemessages   # after editing locale/*/LC_MESSAGES/*.po
```

## Deployment

See [docs/VPS_DEPLOYMENT_GUIDE.md](docs/VPS_DEPLOYMENT_GUIDE.md) for the production recipe (nginx + Docker on a VPS; the web service publishes its port for nginx to proxy, see `nginx/nginx.prod.conf`).

## Contributing

This is a portfolio project, but issues and pull requests are welcome. By contributing you agree that your contributions are licensed under the same terms as the project (see below).

## License

[PolyForm Noncommercial License 1.0.0](LICENSE) — the code is public and viewable for portfolio/educational purposes, but **may not be used for commercial purposes**. See the [LICENSE](LICENSE) file for the full terms.

---

Built with ❤️ using Django, Bootstrap, and a lot of Celery tasks.
