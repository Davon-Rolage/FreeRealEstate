# Adding a New Project to nebularium.space

This guide documents how to deploy a new project (e.g. SilaLingo) as a subdomain
of `nebularium.space` using the existing nginx + Docker infrastructure.

**Prerequisites:** The wildcard cert and `nebularium_proxy` Docker network are already
set up. No DNS or SSL changes are needed for new subdomains.

---

## Overview

```
~/Projects/
├── nebularium/                  ← nginx + portfolio (shared entry point)
├── FreeRealEstate/              ← property.nebularium.space
└── SilaLingo/                   ← silalingo.nebularium.space  ← you are here
```

---

## Step 1 — Clone and Configure the New Project

```bash
cd ~/Projects
git clone git@github.com:Davon-Rolage/SilaLingo.git
cd SilaLingo
cp .env.example .env
nano .env
```

Set these values in `.env`:

```env
ALLOWED_HOSTS=silalingo.nebularium.space
CSRF_TRUSTED_ORIGINS=https://silalingo.nebularium.space
```

---

## Step 2 — Update the Project's docker-compose.yml

The project's `web` service must join the `nebularium_proxy` network so nginx can
reach it. **Every other service** (`db`, `redis`, `celery_worker`, `celery_beat`)
must explicitly join the internal network so they can communicate with `web`.

```yaml
services:
  web:
    container_name: SILA_web      # unique prefix — never reuse FREE_, NEBULA_, etc.
    volumes:
      - .:/app                    # bind mount — required so makemigrations/file changes persist
      - silalingo_staticfiles:/app/static
      - silalingo_mediafiles:/app/media
    networks:
      - SILA_network
      - nebularium_proxy           # ← required for nginx routing

  db:
    networks:
      - SILA_network               # ← must be explicit, or db lands on a separate default network

  redis:
    networks:
      - SILA_network               # ← same

  celery_worker:
    networks:
      - SILA_network               # ← same

  celery_beat:
    networks:
      - SILA_network               # ← same

volumes:
  silalingo_staticfiles:
    name: silalingo_staticfiles
  silalingo_mediafiles:
    name: silalingo_mediafiles

networks:
  SILA_network:
    name: SILA_network
    driver: bridge
  nebularium_proxy:                # ← add this block
    external: true
```

> **Critical:** If any service omits `networks:`, Docker Compose places it on an
> auto-created default network (e.g. `silalingo_default`) instead of `SILA_network`.
> This makes `web` unable to resolve hostnames like `db` or `redis`, producing:
> `could not translate host name "db" to address: Temporary failure in name resolution`

> **Critical:** Static and media files must use **named Docker volumes**
> (`silalingo_staticfiles`, `silalingo_mediafiles`), not bind mounts
> (`./static:/app/static`). Named volumes are what nebularium mounts into nginx.
> Bind mounts are invisible to other containers.

> **Important:** Only the `web` service needs `nebularium_proxy`. Database, Redis,
> and Celery containers should stay on the internal network only — never expose
> them to the shared proxy network.

> **Important:** Remove `ports:` from the `web` service. Nginx reaches it
> internally via the shared network. Exposing ports publicly is unnecessary and
> a security risk. Also remove `ports:` from `db` — exposing PostgreSQL publicly
> (e.g. `0.0.0.0:5432->5432/tcp`) is a security risk.

> **Important:** Keep `- .:/app` bind mount on `web` (and celery services that run
> management commands). Without it, files created inside ephemeral containers
> (e.g. `makemigrations` output) are discarded when the container exits and never
> written to disk on the server.

---

## Step 3 — Add an Nginx Server Block

Edit `~/Projects/nebularium/nginx/nginx.conf` and add two server blocks at the
bottom — one for HTTP→HTTPS redirect, one for the actual HTTPS traffic:

```nginx
# silalingo.nebularium.space → SilaLingo
server {
    listen 80;
    server_name silalingo.nebularium.space;
    return 301 https://silalingo.nebularium.space$request_uri;
}

server {
    listen 443 ssl;
    server_name silalingo.nebularium.space;

    ssl_certificate     /etc/letsencrypt/live/nebularium.space-0001/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/nebularium.space-0001/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    server_tokens off;

    client_max_body_size 50m;

    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    location /static/ {
        alias /app/silalingo_staticfiles/;
        access_log off;
        expires 30d;
        location ~* /\. { deny all; }
    }

    location /media/ {
        alias /app/silalingo_media/;
        access_log off;
        expires 30d;
        location ~* /\. { deny all; }
    }

    location / {
        proxy_pass http://SILA_web:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
    }
}
```

> **Note:** Static/media alias paths use a project-specific prefix
> (`silalingo_staticfiles`) to avoid collisions with other projects mounted into
> the same nginx container.

---

## Step 4 — Mount Static/Media Volumes into Nginx

In `~/Projects/nebularium/docker-compose.yml`, add the new project's volumes to
the nginx service:

```yaml
services:
  nginx:
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/conf.d/default.conf
      - ./portfolio:/portfolio:ro
      - /etc/letsencrypt:/etc/letsencrypt:ro
      # FreeRealEstate
      - freerealestate_staticfiles:/app/staticfiles:ro
      - freerealestate_mediafiles:/app/media:ro
      # SilaLingo  ← add these two lines
      - silalingo_staticfiles:/app/silalingo_staticfiles:ro
      - silalingo_mediafiles:/app/silalingo_media:ro

volumes:
  freerealestate_staticfiles:
    external: true
  freerealestate_mediafiles:
    external: true
  silalingo_staticfiles:        # ← add
    external: true
  silalingo_mediafiles:         # ← add
    external: true
```

> The named volumes (`silalingo_staticfiles`, `silalingo_mediafiles`) must be
> declared in the SilaLingo `docker-compose.yml` before they can be referenced
> as `external` here. See Step 2 for how FreeRealEstate declares its volumes —
> follow the same pattern.

---

## Step 5 — Create Migrations if the App Has None

If the project uses a custom user model app (e.g. `accounts`) that has no
`migrations/` folder yet, you must create them before deploying. Skipping this
causes allauth and other apps that reference the user model to fail with:
`django.db.utils.ProgrammingError: relation "accounts_user" does not exist`

Check first:
```bash
ls ~/Projects/SilaLingo/apps/accounts/
```

If there is no `migrations/` directory:
```bash
# 1. Create the migrations folder on the server
mkdir ~/Projects/SilaLingo/apps/accounts/migrations
touch ~/Projects/SilaLingo/apps/accounts/migrations/__init__.py

# 2. Start containers so the db is available
cd ~/Projects/SilaLingo
docker compose up -d

# 3. Generate and apply migrations, bypassing the entrypoint
docker compose run --rm --entrypoint="" web python manage.py makemigrations accounts
docker compose run --rm --entrypoint="" web python manage.py migrate
```

> **Why `--entrypoint=""`?** The project's `entrypoint.sh` likely runs
> `python manage.py migrate` automatically before the main command. On a fresh
> database this fails (no tables yet), which prevents `makemigrations` from ever
> running. The `--entrypoint=""` flag bypasses the script entirely.

> **Why create `__init__.py` first?** `makemigrations` writes output files to the
> `migrations/` directory. If the directory doesn't exist, the command fails silently
> or errors out before writing anything.

> **Why not just `migrate accounts` first?** Running `migrate accounts` still walks
> the full dependency graph and hits allauth's migrations before `accounts` is
> ready. Running the full `migrate` after `makemigrations accounts` works correctly
> because Django can now resolve the dependency order.

---

## Step 6 — Deploy the New Project

```bash
cd ~/Projects/SilaLingo
docker compose up -d

# Verify both networks are present on the web container
docker inspect SILA_web | grep -A 3 '"Networks"'
# Expected: both SILA_network and nebularium_proxy

# Run migrations (skip if already done in Step 5)
docker compose run --rm --entrypoint="" web python manage.py migrate

# Collect static files into the named volume
docker compose exec web python manage.py collectstatic --noinput
```

---

## Step 7 — Reload Nginx

```bash
cd ~/Projects/nebularium

# Restart nginx to pick up the new volume mounts
docker compose down && docker compose up -d
```

> Use `down && up` (not just `nginx -s reload`) when you've added new volume
> mounts — reload only re-reads the config, it does not apply new mounts.

---

## Step 8 — Verify

```bash
# Check all expected containers are running
docker compose ps -a

# Check SILA_web is on the shared network
docker inspect SILA_web | grep -A 5 Networks

# Test HTTPS
curl -I https://silalingo.nebularium.space
```

Expected: `HTTP/2 200` (or a Django response).

---

## Checklist

- [ ] Project cloned and `.env` configured with correct `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`
- [ ] `container_name` uses a unique prefix (e.g. `SILA_`)
- [ ] `web` service joined to both `SILA_network` and `nebularium_proxy`; `ports:` removed
- [ ] All other services (`db`, `redis`, `celery_*`) explicitly joined to `SILA_network`
- [ ] `db` service has no `ports:` exposed to the host
- [ ] Static/media use named volumes (`silalingo_staticfiles`, `silalingo_mediafiles`), not bind mounts
- [ ] `- .:/app` bind mount present on `web` so management command output persists to disk
- [ ] Custom user model app has a `migrations/` folder with `__init__.py` and `0001_initial.py`
- [ ] Nginx server blocks added for port 80 and 443
- [ ] Static/media volumes mounted into nginx with project-specific alias paths
- [ ] `docker compose up -d` run in the new project directory
- [ ] `docker inspect SILA_web` shows both `SILA_network` and `nebularium_proxy`
- [ ] `docker compose down && docker compose up -d` run in `nebularium/`
- [ ] `curl -I https://silalingo.nebularium.space` returns 200

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `host not found in upstream "SILA_web"` | `SILA_web` not on `nebularium_proxy` | Add network to `web` service, `docker compose up -d` |
| `could not translate host name "db"` | `db`/`redis`/`celery` services missing `networks:` | Add `networks: - SILA_network` to every service, `docker compose up -d` |
| `nebularium_proxy` missing from `docker inspect` | Container created before network was added to compose file | Edit `docker-compose.yml`, then `docker compose up -d` to recreate |
| `external volume "silalingo_staticfiles" not found` | Static/media using bind mounts instead of named volumes, or `collectstatic` not run yet | Switch to named volumes in `docker-compose.yml`, run `collectstatic`, restart nebularium |
| `relation "accounts_user" does not exist` | Custom user model app has no migrations | See Step 5 — create `migrations/` folder and run `makemigrations accounts` |
| `App 'accounts' does not have migrations` | `migrations/__init__.py` missing or migration file not persisted | Ensure `- .:/app` bind mount exists; create `migrations/` manually if needed |
| `makemigrations` says "Created model..." but file is gone | No `- .:/app` bind mount — file written inside ephemeral container and discarded | Add `- .:/app` to web service volumes, or pass `-v $(pwd):/app` to `docker compose run` |
| `CommandError: entrypoint fails before command runs` | `entrypoint.sh` runs `migrate` on startup and crashes on empty db | Use `--entrypoint=""` flag with `docker compose run` |
| Static files 404 | Volume not mounted in nginx | Add volume to nebularium `docker-compose.yml`, restart nginx |
| `DisallowedHost` error | `ALLOWED_HOSTS` missing subdomain | Add `silalingo.nebularium.space` to `.env` |
| `CSRF verification failed` | `CSRF_TRUSTED_ORIGINS` missing | Add `https://silalingo.nebularium.space` to `.env` |
| Site loads but no HTTPS | Wrong cert path in nginx block | Cert path must be `nebularium.space-0001`, not `nebularium.space` |
