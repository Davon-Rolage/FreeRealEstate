# VPS Deployment Guide — nebularium.space

This guide documents the complete, battle-tested process for deploying FreeRealEstate
to a Hostinger VPS with Docker Compose, Nginx, and Let's Encrypt SSL.
It includes every issue encountered and how it was resolved.

---

## Stack Overview

| Component | Technology |
|-----------|-----------|
| Web server | Django + Daphne (ASGI) |
| Background tasks | Celery worker + beat |
| Database | PostgreSQL 15 |
| Cache / Channels | Redis 7 |
| Reverse proxy | Nginx (alpine Docker image) |
| SSL | Let's Encrypt via Certbot |
| Orchestration | Docker Compose |

---

## Prerequisites

- A **Hostinger VPS** (KVM 1 minimum — 1 vCPU / 4 GB RAM) running **Ubuntu 22.04**
- A domain registered on Hostinger (e.g. `nebularium.space`)
- SSH access via PuTTY (Windows) and file access via WinSCP

---

## Step 1 — DNS Configuration on Hostinger

1. Log in to **hPanel → Domains → nebularium.space → DNS / Nameservers**
2. Find the existing `@` A record and **edit** it (do not add a duplicate):

| Type | Name | Points to | TTL |
|------|------|-----------|-----|
| `A` | `@` | `YOUR_VPS_IP` | 3600 |
| `A` | `www` | `YOUR_VPS_IP` | 3600 |

> **Pitfall:** Hostinger auto-creates a CNAME for `www` pointing to the domain.
> You must **delete** that CNAME before adding the `www` A record, otherwise you
> get a conflict error.

> **Pitfall:** If an A record already exists for `@`, **edit** it instead of
> adding a second one. Two A records cause intermittent failures.

DNS propagation takes 5–30 minutes. Verify with:
```
nslookup nebularium.space
```
Expected result: your VPS IP.

---

## Step 2 — Initial VPS Setup

Connect via PuTTY as `root` (or your default user).

```bash
# Update system
apt update && apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com | sh

# Install Docker Compose plugin
apt install docker-compose-plugin -y

# Install Certbot
apt install certbot -y

# Create deploy user
adduser deploy
usermod -aG docker deploy
usermod -aG sudo deploy
```

> **Note:** Always connect as `deploy` for day-to-day work. Use `su - root`
> or a separate PuTTY session as root only when needed.

---

## Step 3 — Open Firewall Ports

### 3a — Hostinger hPanel Firewall

Go to **hPanel → VPS → Firewall** and ensure these rules exist:

| Action | Protocol | Port | Source |
|--------|----------|------|--------|
| Accept | TCP | 80 | Any |
| Accept | TCP | 443 | Any |

Port 22 (SSH) is managed separately by Hostinger.

### 3b — UFW on the server

Run these **in this exact order** (add rules before enabling):

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable    # Type 'y' to confirm — SSH is safe because port 22 is already allowed
sudo ufw status
```

> **Pitfall:** Running `ufw enable` before allowing port 22 locks you out of SSH.
> Always add port 22 first.

---

## Step 4 — Upload the Project

```bash
# Option A: Clone from GitHub (recommended)
# First set up SSH key on the server:
ssh-keygen -t ed25519 -C "your-email@gmail.com"
cat ~/.ssh/id_ed25519.pub   # Copy this to GitHub → Settings → SSH Keys

git clone git@github.com:YOUR_USERNAME/FreeRealEstate.git ~/Projects/FreeRealEstate

# Option B: GitHub with Personal Access Token
git clone https://YOUR_TOKEN@github.com/YOUR_USERNAME/FreeRealEstate.git ~/Projects/FreeRealEstate
```

> **Pitfall:** GitHub no longer supports password authentication. Use SSH keys
> or a Personal Access Token (PAT) with `repo` scope.

---

## Step 5 — Configure the .env File

```bash
cd ~/Projects/FreeRealEstate
nano .env
```

```env
# Django
SECRET_KEY=<generate: docker-compose exec web python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
>
DEBUG=False
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
SITE_URL=https://example.com
CORS_ALLOW_ALL_ORIGINS=False
CORS_ALLOWED_ORIGINS=https://example.com,https://www.example.com
DJANGO_SETTINGS_MODULE=FreeRealEstate.settings

# Database
POSTGRES_DB=freerealestate
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<strong-password>
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0

# Email
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-gmail-app-password
DEFAULT_FROM_EMAIL=noreply@example.com
```

> **Pitfall:** If `ALLOWED_HOSTS` does not include the domain, Django raises
> `DisallowedHost` and returns an empty response — the browser shows
> `ERR_EMPTY_RESPONSE` with no useful error message.

> **Pitfall:** If `DEBUG` is not set, Docker Compose warns
> `"DEBUG" variable is not set` and Django defaults to `False` which is fine,
> but setting it explicitly avoids confusion.

---

## Step 6 — Add Nginx Service to docker-compose.yml

Add this service to `docker-compose.yml` (after `celery-beat`):

```yaml
  nginx:
    image: nginx:alpine
    container_name: FREEREALESTATE_nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.prod.conf:/etc/nginx/conf.d/default.conf
      - ./staticfiles:/app/staticfiles
      - ./media:/app/media
      - /etc/letsencrypt:/etc/letsencrypt:ro
    depends_on:
      - web
    restart: unless-stopped
    networks:
      - FREEREALESTATE_network
```

Also **remove** the `ports: "15050:8000"` from the `web` service so Django
is not directly exposed — only nginx should be publicly accessible.

---

## Step 7 — Obtain SSL Certificate

Run this **before** starting Docker (port 80 must be free):

```bash
sudo certbot certonly --standalone \
  -d nebularium.space -d www.nebularium.space \
  --email your-email@gmail.com --agree-tos --non-interactive
```

Fix certificate directory permissions so the nginx container can read them:

```bash
sudo chmod 755 /etc/letsencrypt/
sudo chmod 755 /etc/letsencrypt/live/
sudo chmod 755 /etc/letsencrypt/live/nebularium.space/
sudo chmod 755 /etc/letsencrypt/archive/
sudo chmod 755 /etc/letsencrypt/archive/nebularium.space/
sudo chmod 644 /etc/letsencrypt/archive/nebularium.space/*.pem
```

> **Pitfall:** By default the archive directory is `0700` (root only). The nginx
> container process cannot traverse it, causing the SSL handshake to fail with
> `unexpected eof while reading` even though the cert files exist.

---

## Step 8 — Nginx Configuration

The final working `nginx/nginx.prod.conf`:

```nginx
server {
    listen 80;
    server_name nebularium.space www.nebularium.space;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name nebularium.space www.nebularium.space;

    ssl_certificate /etc/letsencrypt/live/nebularium.space/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/nebularium.space/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    client_max_body_size 50m;

    # Block requests with obscene/pornographic keywords
    if ($request_uri ~* "(xxx|porn|sex|nude|naked|adult|erotic|nsfw|fuck|shit|cunt|pussy|dick|cock|blowjob|asshole|bitch|slut|whore|spanking|cum|horny|anal|orgasm|fellatio|yaoi|hentai|threesome|rape)") {
        return 444;
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    server_tokens off;

    # Block common exploit attempts
    if ($request_uri ~* "(\.\./|\.php|\.asp|\.jsp|cgi-bin)") {
        return 444;
    }

    # Serve static files directly from filesystem (NOT proxied to Django)
    location /static/ {
        alias /app/staticfiles/;
        access_log off;
        expires 30d;
        location ~* /\. { deny all; }
    }

    # Serve uploaded media files
    location /media/ {
        alias /app/media/;
        access_log off;
        expires 30d;
        location ~* /\. { deny all; }
    }

    # WebSocket endpoints
    location /ws/ {
        proxy_pass http://web:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
        proxy_read_timeout 86400;
        proxy_send_timeout 86400;
    }

    # Known Django paths
    # NOTE: Do NOT include "static" or "media" here — they have dedicated
    # location blocks above. Regex locations take priority over prefix locations,
    # so including them here would proxy static files to Django instead of
    # serving them from the filesystem.
    location ~* "^/(admin|api|accounts|agents|dashboard|profile|ws|favicon\.ico|robots\.txt)/" {
        proxy_pass http://web:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
    }

    location / {
        proxy_pass http://web:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
    }
}
```

> **Pitfall:** The original config had a trailing `|` in the keyword-blocking
> regex: `(xxx|...|rape|)`. The empty alternative matched **every URL**,
> silently returning 444 for all requests. Remove the trailing `|`.

> **Pitfall:** Including `static` and `media` in the regex location block causes
> static files to be proxied to Django (404) instead of served by nginx directly,
> because regex locations take priority over prefix locations in nginx.

---

## Step 9 — Dockerfile Fix (staticfiles permissions)

The `appuser` inside the container needs write access to `staticfiles` and `media`
before `collectstatic` runs. Add the `mkdir` line to the Dockerfile:

```dockerfile
# Create and switch to non-root user
RUN adduser --disabled-password --gecos '' appuser
RUN mkdir -p /app/staticfiles /app/media \
    && chown -R appuser:appuser /app
USER appuser
```

> **Pitfall:** Without pre-creating these directories, `collectstatic` fails with
> `PermissionError: [Errno 13] Permission denied: '/app/staticfiles'`.

---

## Step 10 — Migration Fix (Circular Dependency)

`accounts/migrations/0002_initial.py` must **not** have `initial = True`.
Having that flag on a non-first migration causes Django to inject automatic
cross-app dependencies, creating a circular chain:

```
accounts.0001_initial → agents.0001_initial → accounts.0001_initial
```

Ensure the file starts like this (no `initial = True`):

```python
class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
        ('agents', '0001_initial'),
    ]
```

> **Pitfall:** Running `makemigrations` regenerates this file and re-adds
> `initial = True`. Always create migrations locally and push them.
> Never run `makemigrations` on the server.

---

## Step 11 — Build and Launch

```bash
cd ~/Projects/FreeRealEstate

# Build images
docker compose build

# Run database migrations (use --user root to avoid permission issues)
docker compose exec --user root web python manage.py migrate

# Collect static files
docker compose run --rm web python manage.py collectstatic --noinput

# Create superuser (optional)
docker compose exec web python manage.py createsuperuser

# Start everything
docker compose up -d

# Verify all containers are running
docker compose ps
```

Expected output from `docker compose ps`:

| Container | Status |
|-----------|--------|
| FREEREALESTATE_web | Up |
| FREEREALESTATE_postgres | Up |
| FREEREALESTATE_redis | Up |
| FREEREALESTATE_celery_worker | Up |
| FREEREALESTATE_celery_beat | Up |

---

## Step 12 — SSL Auto-Renewal

```bash
crontab -e
```

Add:
```
0 3 * * * certbot renew --quiet && docker compose -f /home/deploy/Projects/FreeRealEstate/docker-compose.yml restart nginx
```

---

## Useful Diagnostic Commands

```bash
# Watch live logs
docker compose logs -f web
docker compose logs -f nginx

# Test SSL locally
curl -vk https://localhost

# Test Django is reachable from nginx container
docker compose exec nginx wget -O- http://web:8000/ 2>&1 | head -5

# Validate nginx config
docker compose exec nginx nginx -t

# Check what nginx actually loaded
docker compose exec nginx nginx -T 2>&1 | grep ssl_cert

# Check Django's live settings
docker compose exec web python manage.py shell -c \
  "from django.conf import settings; print(settings.ALLOWED_HOSTS, settings.DEBUG)"

# Check what's listening on ports 80/443
sudo ss -tlnp | grep -E ':80|:443'

# Check env variables inside container
docker compose exec web env | grep -E 'ALLOWED_HOSTS|DEBUG|CSRF'
```

---

## Troubleshooting Reference

| Symptom | Cause | Fix |
|---------|-------|-----|
| `ERR_CONNECTION_TIMED_OUT` | Firewall blocking ports | Open 80/443 in hPanel + UFW |
| `ERR_EMPTY_RESPONSE` (all URLs) | Nginx regex `(..\\|rape\\|)` empty alternative matches everything | Remove trailing `\|` from keyword-block regex |
| `ERR_EMPTY_RESPONSE` after SSL | `ALLOWED_HOSTS` missing domain | Add domain to `ALLOWED_HOSTS` in `.env` |
| `unexpected eof while reading` | Nginx container can't read SSL certs | `chmod 755` on letsencrypt archive directories |
| `DisallowedHost: web:8000` | `ALLOWED_HOSTS` set incorrectly | Set `ALLOWED_HOSTS=nebularium.space,www.nebularium.space` |
| Static files 404 | `static`/`media` in regex location block | Remove them — regex takes priority over prefix locations |
| `PermissionError` on collectstatic | `staticfiles` dir not pre-created | Add `mkdir -p /app/staticfiles /app/media` to Dockerfile |
| `CircularDependencyError` migrations | `initial = True` on `accounts.0002` | Remove `initial = True` from that migration |
| DNS conflict adding A record | Existing CNAME for `www` | Delete CNAME first, then add A record |
| Git clone password rejected | GitHub removed password auth | Use SSH key or Personal Access Token |
