# FreeRealEstate — Comprehensive Developer Walkthrough

> **Note on Project Naming:** The codebase on disk is named `FreeRealEstate`. The user requested analysis of "SilaLingo"; this appears to be the production brand or public-facing name. All paths, module names, and settings references use `FreeRealEstate`.

---

## I. PROJECT OVERVIEW & TECH STACK IDENTIFICATION

### Core Framework

| Component | Version / Requirement | Notes |
|-----------|----------------------|-------|
| **Django** | 5.2.8 | Confirmed in `requirements.txt` |
| **Python** | 3.11+ (CI), 3.14 (Dockerfile) | Dockerfile uses `python:3.14-slim`; CI pins 3.11 |
| **Django REST Framework** | 3.16.1 | Token auth + session auth hybrid |
| **Django Channels** | 4.3.2 | ASGI + WebSocket support |

[NEEDS VERIFICATION] The Dockerfile claims Python 3.14 while CI tests against 3.11. Confirm the production runtime before deployment.

### Architecture Pattern

**Hybrid approach** — server-rendered Django templates for the web frontend, with Django REST Framework API endpoints powering a separate React Native mobile application.

- **Web:** Traditional Django CBVs/FBVs → Bootstrap 5 templates
- **Mobile API:** Custom FBVs with `@api_view`, `@token_required`, and `@optional_token_auth` decorators (not DRF ViewSets)
- **Real-time:** Django Channels WebSocket consumers for messaging
- **Monolith:** Single Django codebase, single database

### WSGI/ASGI Configuration

| Server | Usage | Configuration |
|--------|-------|---------------|
| **Daphne** | Production ASGI server | `docker-compose.yml` runs `daphne -b 0.0.0.0 -p 8000 FreeRealEstate.asgi:application` |
| **Gunicorn** | Available but unused in Docker | Present in `requirements.txt` (23.0.0) |
| **Django WSGI** | Fallback / local dev | `FreeRealEstate.wsgi.application` |

ASGI is configured with `ProtocolTypeRouter`:
- HTTP → standard Django ASGI app
- WebSocket → `AuthMiddlewareStack` → `URLRouter` (`apps.messaging.routing.websocket_urlpatterns`)

✅ **Fixed:** `CHANNEL_LAYERS` now uses `channels_redis.core.RedisChannelLayer` with the `REDIS_URL` environment variable. This enables horizontal scaling across multiple Daphne workers and containers. See `docs/REDIS_CHANNELS_AND_CACHING_REFACTOR.md` for implementation details.

### Database Layer

| Aspect | Detail |
|--------|--------|
| **Primary DB** | PostgreSQL (15 in Docker, 15-alpine in compose) |
| **Driver** | `psycopg2-binary==2.9.11` |
| **ORM** | Standard Django ORM — no raw SQL patterns detected in views |
| **Connection pooling** | ✅ `CONN_MAX_AGE=600` configured for persistent connections |
| **Read replicas** | None |
| **Multi-database routing** | None |

Migration strategy uses standard Django migrations. No squash migrations or custom migration operations detected.

### Caching Strategy

| Layer | Backend | Usage |
|-------|---------|-------|
| **Django cache** | `django.core.cache.backends.redis.RedisCache` | Shared across all workers/containers via Redis |
| **ImageKit cache** | Memcached-safe keys, 1-year timeout | `django-imagekit` generated image spec caching |
| **Session storage** | Database-backed (default) | `django.contrib.sessions` |

✅ **Fixed:** `CACHES` is now explicitly configured with `django.core.cache.backends.redis.RedisCache`, backed by the same Redis instance used for Celery and Channels. The `CacheMixin` is now effective in multi-worker deployments.

### Task Queue

| Component | Configuration |
|-----------|---------------|
| **Framework** | Celery 5.3.0 |
| **Broker** | Redis (`redis://redis:6379/0`) |
| **Result backend** | Redis (`redis://redis:6379/0`) |
| **Beat scheduler** | `celery beat` running as separate container |
| **Serializer** | JSON |

**Periodic tasks (`CELERY_BEAT_SCHEDULE`):**

| Task | Schedule | Location |
|------|----------|----------|
| `create_backup` | Daily (86400s) | `apps.notifications.tasks` |
| `cleanup-sessions` | Daily (86400s) | `apps.notifications.tasks` |
| `cleanup-expired-tokens` | Every 6 hours (21600s) | `apps.core.tasks` |
| `rotate-featured` | Hourly (3600s) | `apps.notifications.tasks` |
| `generate-sitemap` | Daily (86400s) | `apps.notifications.tasks` |
| `send-saved-search-alerts` | Daily at 9:00 AM | `apps.core.tasks` |
| `optimize-images` | Sunday 2:00 AM | `apps.notifications.tasks` |

### Search

- **Implementation:** Custom full-text search using a denormalized `search_text` field on `core.Listing`
- **Mechanism:** `search_text` is auto-populated in `Listing.save()` with `title + description + address + city`
- **No Elasticsearch, Whoosh, or Haystack** in active use (test settings reference `haystack` with `SimpleEngine`, but no search backend is installed)

### Storage

| Type | Configuration |
|------|---------------|
| **Static files** | Local filesystem (`STATIC_ROOT = BASE_DIR / 'staticfiles'`) |
| **Media files** | Local filesystem (`MEDIA_ROOT = BASE_DIR / 'media'`) |
| **Image processing** | `django-imagekit` with custom `AddWatermark` processor |

No AWS S3, GCS, Azure, or `django-storages` configuration detected. The production `nginx.prod.conf` serves `/static/` and `/media/` from local filesystem volumes.

### Additional Services

| Service | Integration | Notes |
|---------|-------------|-------|
| **Email** | SMTP (configurable via `python-decouple`) | Defaults to console backend in dev; Hostinger SMTP referenced in `.env.example` |
| **Payments** | ❌ None | No Stripe, PayPal, or Square detected |
| **SMS** | ❌ None | No Twilio, AWS SNS, etc. |
| **Monitoring** | ❌ None | No Sentry, New Relic, or Datadog |
| **Analytics** | ❌ None | No Google Analytics, Mixpanel, etc. |
| **CDN** | ❌ None | Static/media served directly by Nginx |
| **Redis** | ✅ Used | Shared cache, Channels layer, and Celery broker |

---

## II. PROJECT STRUCTURE & ORGANIZATION

### Directory Tree (ASCII)

```
FreeRealEstate/
├── FreeRealEstate/          # Project configuration (not renamed to config/)
│   ├── __init__.py
│   ├── settings.py               # Single settings file (not split)
│   ├── test_settings.py          # Test overrides (imports main settings)
│   ├── urls.py                   # Root URLconf
│   ├── wsgi.py
│   ├── asgi.py                   # Channels ASGI config
│   └── celery.py                 # Celery app configuration
│
├── apps/                         # All Django apps grouped here
│   ├── accounts/                 # User/Profile auth, login, registration
│   ├── agents/                   # Agent profiles, verification, agencies
│   ├── core/                     # Listings, property types, images, features
│   ├── favorites/                # User favorites/bookmarks
│   ├── listings/                 # Views/URLs for listings (models.py is EMPTY)
│   ├── messaging/                # Threads, messages, WebSocket consumers
│   ├── notifications/            # In-app notifications, emails, Celery tasks
│   └── search/                   # Saved searches, search history
│
├── mobile/                       # Expo SDK 54 + React Native 0.81 (separate)
│   ├── app/                      # Expo Router file-based routing
│   ├── components/
│   ├── config/api.ts             # Django API client config
│   ├── contexts/                 # AuthContext, ThemeContext
│   └── package.json
│
├── tests/                        # Centralized test suite
│   ├── factories*.py             # factory_boy factories
│   ├── test_*_django.py          # Model tests
│   ├── test_*_views.py           # View tests
│   └── translations/             # i18n test scripts
│
├── utils/                        # Shared utilities
│   ├── decorators.py             # Custom view decorators
│   ├── helpers.py                # Business logic helpers
│   ├── mixins.py                 # Custom CBV mixins
│   └── validators.py             # Field validators
│
├── templates/
│   ├── base.html                 # Single root template
│   ├── apps/                     # App-specific templates
│   ├── includes/                 # Navbar, footer, pagination
│   └── emails/                   # Email templates
│
├── static/
│   ├── js/                       # main.js, shared-layout-sort.js, pages/*.js, components/*.js
│   ├── css/                      # Bootstrap 5 overrides + custom components
│   └── images/
│
├── locale/                       # i18n: en, th, ru, zh
├── docs/                         # Markdown guides (deployment, testing, etc.)
├── nginx/nginx.prod.conf         # Production Nginx config
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

### Settings Organization

**Single-file settings** (`FreeRealEstate/settings.py`) — not split into `base/dev/prod/test.py`.

Environment variables managed via **`python-decouple`** (`config()` function):

```python
SECRET_KEY = config('SECRET_KEY', default='django-insecure-...')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='...', cast=lambda v: [...])
```

⚠️ **Security concern:** The default `SECRET_KEY` fallback is a hardcoded insecure value. In production, if `.env` is missing, the app will run with a predictable secret.

**Environment-specific overrides:**
- `test_settings.py` imports everything from `settings.py` and overrides database, middleware, apps, cache, Celery, etc.
- Debug toolbar is conditionally injected: if `DEBUG` and not `TESTING`, `daphne` and `debug_toolbar` are prepended to `INSTALLED_APPS` and `MIDDLEWARE`.

### App Architecture

Apps are grouped under `apps/`. Below is the domain responsibility of each:

| App | Domain | Models | Pattern |
|-----|--------|--------|---------|
| `accounts` | User authentication, unified profiles, blocking | `User`, `Profile`, `BlockedUser` | Fat models (Profile has agent fields too) |
| `agents` | Agent-specific data, verification, agencies | `AgentProfile`, `Agency`, `AgentVerificationRequest`, `VerificationDocument` | Signals + methods on models |
| `core` | **Stub** (models migrated to `listings`) | *(see listings)* | `apps/core/models.py` is now a 4-line stub |
| `favorites` | User favorites | `Favorite` | Simple model |
| `messaging` | Threads, messages, WebSocket consumers | `Thread`, `Message` | Model methods for business logic |
| `notifications` | In-app + email notifications | `Notification`, `EmailNotification` | Celery tasks for delivery |
| `search` | Saved searches, search history | `SavedSearch`, `SearchHistory` | `clean()` validation |
| `listings` | **All listing/property models** | `Listing`, `ListingImage`, `PropertyFeature`, `PropertyType`, `Availability` | Custom managers (`ListingManager`, `ListingImageManager`); views import these models |

✅ **Fixed:** Listing models were migrated from `apps/core/models.py` to `apps/listings/models.py`. `apps/core/models.py` is now a 4-line stub. The `listings` app properly owns its models, views, and URLs.

**Custom Managers and QuerySets:**

| Model | Manager | Methods |
|-------|---------|---------|
| `core.Listing` | `ListingManager` | `.active()`, `.featured()` |
| `core.ListingImage` | `ListingImageManager` | `.primary()` |

**Signals:**
- `agents.signals`: `post_save` on `AgentProfile` auto-creates `AgentVerificationRequest`
- `accounts.signals`: Likely creates `Profile` on `User` creation (inferred from `create_user_profile` helper)

---

## III. BACKEND ARCHITECTURE PATTERNS

### DRY (Don't Repeat Yourself)

✅ **Abstract base patterns:**
- No abstract base models detected, but `utils/mixins.py` provides reusable CBV mixins (`AgentRequiredMixin`, `OwnerRequiredMixin`, `AjaxFormMixin`, `CacheMixin`, `SoftDeleteMixin`, etc.)
- `utils/helpers.py` centralizes common operations: slug generation, currency formatting, geocoding, email sending, thumbnail creation
- `utils/validators.py` contains 15+ reusable field validators

⚠️ **DRY violations detected:**
- `getCookie('csrftoken')` is duplicated in **every inline script** across templates instead of relying solely on `main.js`
- `get_client_ip(request)` exists in both `utils/decorators.py` and `utils/helpers.py`

### SOLID Principles

| Principle | Assessment |
|-----------|------------|
| **Single Responsibility** | ⚠️ Mixed. `core` app handles listings, images, features, property types, AND availability — broad scope. `Profile` model in `accounts` contains both user and agent fields. Views are a mix of thin CBVs and thick FBVs with direct business logic. |
| **Open/Closed** | ❌ Limited extensibility. No plugin architecture, hooks, or signals-based extension points beyond standard Django. Custom mixins are closed for extension without modification. |
| **Liskov Substitution** | ✅ `User` extends `AbstractUser` without breaking auth. Custom backends (`EmailOrUsernameBackend`) substitute cleanly. |
| **Interface Segregation** | ⚠️ DRF serializers are minimal (only in `accounts/serializers.py`). Mobile API uses raw `JsonResponse` from FBVs rather than serializers, which loosely couples the API shape to view code. |
| **Dependency Inversion** | ❌ Tight coupling. Views directly import models. No service layer abstraction. Celery tasks directly import models. |

### Separation of Concerns

**No formal service layer.** Business logic lives in:

| Location | Examples |
|----------|----------|
| **Models** | `Listing.save()`, `Thread.mark_as_read()`, `AgentVerificationRequest.approve()` |
| **Views (FBVs)** | AJAX handlers, API endpoints, form processing |
| **Celery tasks** | Email delivery, image processing, backups, search alerts |
| **Helpers** | `utils/helpers.py` — geocoding, mortgage calc, keyword extraction |

**No repository pattern or selectors.py.** Query encapsulation is minimal:
- `ListingManager.active()` and `.featured()` provide basic filtering
- Views perform inline filtering with `Q()` objects and `request.GET` parameters

**N+1 Query Prevention:**
- `select_related` and `prefetch_related` are used in some views but not systematically
- `ListingImage` has `related_name='images'` on `Listing`
- ✅ **Fixed:** `InboxView` now annotates `last_message_content`, `last_message_time`, and `last_message_sender` via `Subquery`, eliminating N+1 from `Thread.get_last_message()`
- ⚠️ `Listing.get_primary_image()` still causes N+1 in list views without `prefetch_related('images')`

### CRUD Implementation

| App | Create | Read | Update | Delete |
|-----|--------|------|--------|--------|
| `accounts` | django-allauth `SignupView` | `ProfileView` (CBV) | `ProfileUpdateView` (CBV) | `delete_account` (FBV) |
| `agents` | `AgentCreateView` (CBV) | `AgentDetailView` (CBV) | — | — |
| `listings` | `ListingCreateView` (CBV) | `ListingDetailView` (CBV) | `ListingUpdateView` (CBV) | `ListingDeleteView` (CBV) |
| `messaging` | `ComposeView` (CBV) | `InboxView`, `ThreadView` (CBV) | `mark_thread_read` (FBV) | `delete_thread` (FBV) |
| `favorites` | `toggle_favorite` (FBV) | `FavoriteListView` (CBV) | `update_notes` (FBV) | `toggle_favorite` (FBV) |
| `search` | `SavedSearchCreateView` (CBV) | `SearchView` (CBV) | `toggle_email_alerts` (FBV) | `SavedSearchDeleteView` (CBV) |

**Custom CBV mixins used:**
- `AjaxFormMixin` — returns `JsonResponse` for XHR requests
- `OwnerRequiredMixin` — ensures `obj.user == request.user`

### Authentication & Authorization

| Aspect | Implementation |
|--------|----------------|
| **User model** | Custom `accounts.User` extending `AbstractUser`; `USERNAME_FIELD = 'email'` |
| **Backend** | `EmailOrUsernameBackend` — allows login with either email or username; auto-reactivates deactivated accounts |
| **Session auth** | Django default (for web) |
| **API auth** | DRF `TokenAuthentication` + `SessionAuthentication` |
| **Mobile auth** | Custom `@token_required` decorator reads `Authorization: Token <key>` header |
| **User hijacking** | `django-hijack` with custom permission check (`hijack_permissions.py`) |
| **Permissions** | Django built-in (`PermissionRequiredMixin`), custom mixins (`AgentRequiredMixin`, `SuperuserRequiredMixin`) |
| **RBAC** | Basic Django groups/permissions; `moderators` group created via management command for verification reviewers |
| **Row-level permissions** | Manual checks in views (`OwnerRequiredMixin`); no `django-guardian` or `rules` |

### Form Handling

- **Django Forms + Crispy Forms:** `django-crispy-forms` with `crispy-bootstrap5` pack is installed
- **Actual usage:** ⚠️ Crispy forms are loaded in templates but **most forms are hand-crafted Bootstrap 5 HTML** with manual `{% csrf_token %}` and field loops
- **AJAX forms:** `AjaxFormMixin` detects `X-Requested-With: XMLHttpRequest` and returns JSON
- **File uploads:** Manual `FormData` handling in JavaScript; `ListingCreateView`/`ListingUpdateView` process image uploads via separate AJAX endpoints (`upload_images`, `delete_image`)

### API Architecture

| Aspect | Detail |
|--------|--------|
| **DRF version** | 3.16.1 |
| **Configuration** | Session + Token auth; `IsAuthenticated` default permission; PageNumber pagination with page size 20 |
| **Serializer hierarchy** | Minimal — only `accounts/serializers.py` (`LoginSerializer`, `UserProfileSerializer`, `UserStatsSerializer`) |
| **View style** | **Not ViewSets.** Mobile API uses plain FBVs with `@api_view` or no decorator, returning `JsonResponse` |
| **Pagination** | DRF `PageNumberPagination` for DRF endpoints; manual pagination in custom FBVs |
| **Filtering** | Manual `Q()` objects in views; no `django-filter` |
| **Throttling** | ❌ None configured in `REST_FRAMEWORK` settings |
| **API versioning** | ❌ None |
| **Documentation** | ❌ No Swagger, drf-yasg, or coreapi |

---

## IV. FRONTEND ARCHITECTURE & JAVASCRIPT ORGANIZATION

### Template System

| Aspect | Detail |
|--------|--------|
| **Engine** | Django Templates (not Jinja2) |
| **Inheritance** | Single root `base.html`; all templates extend it directly |
| **Blocks** | `title`, `extra_css`, `content`, `extra_js` |
| **Includes** | `includes/navbar.html`, `includes/footer.html`, `includes/messages.html`, `includes/pagination.html` |
| **Custom tags** | Only 2: `user_avatar` (accounts), `agent_avatar` (agents) |
| **Template caching** | ❌ Not configured |

### Static Files Pipeline

| Aspect | Detail |
|--------|--------|
| **Framework** | Django staticfiles (no WhiteNoise in settings, though installed) |
| **Production serving** | Nginx serves `/static/` and `/media/` directly from filesystem |
| **Bundler** | ❌ **None** for the web frontend |
| **CSS framework** | Bootstrap 5.3.8 (CDN) + Bootstrap Icons 1.11.0 |
| **Custom CSS** | `main.css` (imports component/page CSS), `utilities.css` (~1090 lines), `components/*.css`, `pages/*.css` |
| **Cache busting** | ✅ Manual query string on both CSS and JS (`?v=1.0.1`) applied to all static files |

### JavaScript Architecture (CRITICAL)

**Organization: Global scripts, no module system.**

| File | Purpose | Scope |
|------|---------|-------|
| `static/js/main.js` (383 lines) | Global init, navbar, carousels, tooltips, modals, `makeAjaxRequest`, `formatCurrency`, `debounce` | Loaded in `base.html` for all pages |
| `static/js/shared-layout-sort.js` (77 lines) | Sort toggles, layout switching (grid/list) | Loaded on search, listings list, favorites |

**Page-specific JS** is loaded via `<script src="{% static 'js/pages/...' %}">` inside `{% block extra_js %}` in individual templates. No inline `<script>` blocks exist — `tests/test_csp_compliance.py` enforces strict CSP compliance (no inline JS/CSS/event handlers).

**Module system:** None. No ES modules, no import/export, no bundler.
**State management:** `localStorage` for layout preferences and filter section toggles.
**No frontend framework:** No React, Vue, Alpine.js, or HTMX in the web frontend.

### Django ↔ JavaScript Integration

| Pattern | Usage | Assessment |
|---------|-------|------------|
| **Template variables in inline JS** | Very common — `const currentUserAvatar = {% if ... %}...{% endif %}` | ⚠️ Tight coupling; breaks if template context changes |
| **`data-*` attributes** | Common — `data-favorite-id`, `data-thread-id`, `data-action` | ✅ Preferred pattern for per-element state |
| **`json_script` filter** | ❌ **Not used anywhere** | Missing opportunity for safe JSON embedding |
| **Global window variables** | `window.RealEstate = {...}` in `main.js` | ⚠️ Global namespace pollution |
| **Django URLs in JS** | Hardcoded relative paths (`/messages/?thread=${id}`) or Django `{% url %}` inside template strings | ⚠️ No `django-js-reverse`; URLs can drift |
| **CSRF token** | `getCookie('csrftoken')` duplicated across templates, or read from hidden form input | Functional but repetitive |
| **Static file URLs in JS** | Not referenced in JS; all image paths come from template variables or API responses | ✅ Clean separation |

### AJAX & Asynchronous Communication

**Request library:** Native `fetch()` API exclusively. No jQuery, Axios, or HTMX.

**Common `fetch` pattern (duplicated in ~15 templates):**

```javascript
fetch(`/some/endpoint/${id}/`, {
    method: 'POST',
    headers: {
        'X-CSRFToken': getCookie('csrftoken'),
        'Content-Type': 'application/json'
    }
})
.then(r => r.json())
.then(data => { ... })
.catch(error => { ... });
```

**AJAX endpoints by feature:**
- **Favorites:** `toggle_favorite`, `update_notes`, `set_price_alert`, `export_favorites`
- **Listings:** `toggle_favorite`, `upload_images`, `delete_image`, `track_property_view`
- **Messaging:** `send_message`, `delete_thread`, `mark_thread_read`, `toggle_pin_thread`, `search_users`
- **Notifications:** `mark_notification_read`, `mark_all_read`, `delete_notification`, `get_unread_count`
- **Search:** `save_search`, `run_saved_search`, `toggle_email_alerts`, `search_suggestions`
- **Accounts:** `update_notification_settings`, `change_profile_photo`, `block_user`

**Real-time:** WebSocket in `base.html` connects to `/ws/notifications/` for message toast popups. Separate WebSocket at `/ws/chat/<thread_id>/` for live messaging.

### Frontend-Backend Coupling

**Tightly coupled server-rendered app with API graft.** The web frontend cannot function without JavaScript (AJAX form submissions, favorite toggles, messaging). The mobile app consumes a separate set of API endpoints that overlap but are not unified with the web views.

---

## V. DATA LAYER & MODELS

### Model Design

**No abstract base classes.** Models do not inherit from a shared `TimestampedModel` or `BaseModel`; each repeats `created_at`/`updated_at` fields individually.

**Cache invalidation signals:** `apps/core/signals.py` and `apps/agents/signals.py` automatically invalidate Redis cache keys when `Listing`, `PropertyType`, `Availability`, or `AgentProfile` instances are saved or deleted.

**Custom model fields:** None detected; all standard Django fields.

**Indexes (well-designed):**

| Model | Indexes | Rationale |
|-------|---------|-----------|
| `Listing` | `city`, `property_type`, `['is_public', 'is_active']`, `['-created_at']`, `sale_price`, `rent_price`, composite `listing_public_active_created`, composite `listing_city_type` | ✅ Covers search, filtering, and admin list views |
| `Thread` | `['sender', 'recipient']`, `updated_at`, `created_at`, `deleted_by_sender`, `deleted_by_recipient` | ✅ Messaging inbox queries |
| `Message` | `['thread', 'created_at']`, `['sender', 'created_at']`, `is_read` | ✅ Thread detail and unread counts |
| `SavedSearch` | `['user', 'email_alerts']`, `last_alert_sent` | ✅ Alert batch processing |
| `BlockedUser` | `['blocker', 'blocked']`, `['blocked']` | ✅ Block checks |

**JSONField usage:**
- `accounts.Profile.social_links` — dict of platform URLs
- `accounts.Profile.service_areas` — list of regions
- `accounts.Profile.saved_searches` — list of saved search params
- `accounts.Profile.verification_documents` — list of document metadata
- `search.SavedSearch.search_params` — entire search query dict
- `search.SearchHistory.search_params` — same

**Soft deletion:** Partial. `SoftDeleteMixin` exists in `utils/mixins.py` but sets `is_deleted=True` on models that have the field. However, most models **do not** have an `is_deleted` field. `Listing` has `is_active` which serves a similar purpose. ✅ **`Thread` and `Message` now correctly implement per-user soft deletion:** `delete_thread` sets `deleted_by_sender` / `deleted_by_recipient` flags (not `is_active=False`), and querysets filter based on the requesting user's delete flag.

### Database Patterns

| Pattern | Implementation |
|---------|----------------|
| **Migration strategy** | Linear standard migrations; no squashing detected |
| **Data seeding** | `generate_fake_data` management command (creates users, agents, listings with real images from Lorem Picsum) |
| **Fixtures** | `factory_boy` in tests; no Django JSON fixtures detected |
| **Triggers / raw SQL** | None |
| **Connection pooling** | None |
| **Multi-tenancy** | None |

### ORM Usage

**Raw SQL:** None detected in views or models.

**Query optimization:**
- `select_related` used sparingly in views
- `prefetch_related` not systematically applied
- `Listing.get_primary_image()` does a filter query; calling this in a list view causes N+1

**Custom QuerySets/Managers:**
- `ListingManager.active()` → `is_active=True, is_public=True`
- `ListingManager.featured()` → `is_featured=True, is_active=True, is_public=True`
- `ListingImageManager.primary()` → `is_primary=True`

**Transactions:** `django-imagekit` processing task uses `transaction.atomic()` in `optimize_property_images`. No explicit `@transaction.atomic` on views detected.

---

## VI. TESTING STRATEGY

### Test Framework

| Tool | Usage |
|------|-------|
| **Django `TestCase`** | Primary — almost all tests inherit from it |
| **`pytest` + `pytest-django`** | Configured in `pytest.ini` with 80% coverage threshold; used via `python manage.py run_tests` wrapper |
| **`pytest-cov`** | Coverage reporting (HTML + terminal missing) |
| **`pytest-xdist`** | Parallel test execution (`--parallel=4` in CI) |
| **`factory_boy`** | Test data generation |
| **`unittest.mock`** | Mocking (`patch`, `MagicMock`) |

### Test Organization

**Centralized `tests/` directory** (not mirroring app structure). Files are named by domain:

```
tests/
├── test_accounts_backends.py
├── test_accounts_django.py
├── test_accounts_views.py
├── test_agents_django.py
├── test_agents_views_simple.py
├── test_core_django.py
├── test_listings_django.py
├── test_listings_views.py
├── test_messaging_django.py
├── test_notifications_django.py
├── test_favorites_django.py
├── test_search_views.py
├── test_auth_api.py
└── translations/
```

⚠️ **Three empty test files exist:** `test_accounts_views_extended.py`, `test_agents_views_extended.py`, `test_listing_create_view_new.py`.

### Test Types

| Type | Coverage | Notes |
|------|----------|-------|
| **Unit (models, utilities)** | Extensive | Every app has `_django.py` tests for models |
| **Integration (views)** | Good | `test_listings_views.py` is ~1100 lines covering CRUD, APIs, images, comparisons |
| **API tests** | Moderate | `test_auth_api.py`, mobile API tested in view tests |
| **WebSocket tests** | Minimal | Marked in `pytest.ini` but not deeply covered |
| **E2E / Selenium** | ❌ None | No Playwright, Cypress, or Selenium |
| **Performance** | ❌ None | No Locust or JMeter |

### CI/CD Integration

GitHub Actions workflow (`.github/workflows/test.yml`):
1. **Backend tests** against PostgreSQL 15 + Redis 7; parallel=4; coverage uploaded to Codecov
2. **Frontend tests** (mobile): ESLint, TypeScript check, Jest with coverage
3. **Integration tests:** Starts Django dev server, runs API integration tests and WebSocket tests

---

## VII. DEVOPS & DEPLOYMENT

### Containerization

| Aspect | Detail |
|--------|--------|
| **Dockerfile** | Single-stage build; `python:3.14-slim`; installs `build-essential`, `libpq-dev`, `gdal-bin`, `libgdal-dev`, `gettext` |
| **docker-compose** | 5 services: `postgres`, `redis`, `web` (Daphne), `celery-worker`, `celery-beat` |
| **Volumes** | Named volumes for `postgres_data`, `redis_data`, `staticfiles`, `mediafiles` |
| **Multi-stage builds** | ❌ No — single stage |
| **Non-root user** | ✅ `appuser` created and used |
| **Orchestration** | Docker Compose only; no Kubernetes or ECS |

⚠️ **Docker concern:** `docker-compose.yml` mounts host `.:/app` as a volume in the `web` service. This is a development convenience that should not be present in production compose files.

### Environment Management

- `.env.example` documents variables but is **not comprehensive** (missing Celery, Channels, ImageKit configs)
- `python-decouple` reads from environment; no `.env` file parser like `django-environ`
- **Feature flags:** None detected (no `django-waffle`, `flagsmith`, or custom flags)

### Web Server Configuration

**Nginx (`nginx/nginx.prod.conf`):**
- HTTPS redirect on port 80
- SSL with Let's Encrypt certificates
- `client_max_body_size 50m`
- Static and media file serving with 30-day expiry
- WebSocket proxying with upgrade headers
- Content filtering (blocks obscene keywords in URI)
- Security headers: `X-Frame-Options`, `X-Content-Type-Options`, `X-XSS-Protection`, `Referrer-Policy`
- `server_tokens off`

⚠️ **Nginx concern:** Rate limiting is commented out (`# limit_req zone=...`). The `limit_req_zone` directive is noted as needing to be in the `http` block of the main `nginx.conf`.

### Background Processing

- **Celery worker** runs as separate container
- **Celery beat** runs as separate container
- **Flower** is installed (`flower==2.0.1`) but not exposed in Docker Compose
- **Health checks:** None configured in compose
- **Dead letter queues:** None

---

## VIII. SECURITY ANALYSIS

| Control | Status | Notes |
|---------|--------|-------|
| **Auth / sessions** | ✅ Django default session auth + DRF Token auth for mobile |
| **Password hashing** | ✅ PBKDF2 (Django default); test settings downgrade to MD5 for speed |
| **SQL injection** | ✅ All queries use ORM; no raw SQL in views |
| **XSS** | ⚠️ Templates auto-escape. CSP headers are enforced — `tests/test_csp_compliance.py` scans all templates for inline JS/CSS/event handlers. `AGENTS.md` mandates strict CSP with no `unsafe-inline`. All JS uses external files and `data-*` attributes for passing Django data. |
| **CSRF** | ✅ `CsrfViewMiddleware` active; `CSRF_TRUSTED_ORIGINS` configured; custom `CORS_ALLOW_HEADERS` includes `x-csrftoken` |
| **Clickjacking** | ✅ `X_FRAME_OPTIONS = 'DENY'`; Nginx aligned to `DENY` — no conflict |
| **CORS** | ✅ Default changed to `False`; developers must explicitly set `True` in `.env` for local dev |
| **Rate limiting** | ⚠️ Partial. Messaging endpoints (`send_message`, WebSocket `receive`) now have per-user rate limiting (30/min HTTP, 60/min WebSocket) via Django cache + Redis. However, other views still lack rate limiting. Nginx rate limiting is commented out. |
| **File uploads** | ✅ Model-level validators (`validate_image_size`, `validate_image_format`) plus view-level `validate_image_upload()` and `validate_document_upload()`. ClamAV virus scanning integrated (`scan_file_for_viruses()`) with graceful degradation if unavailable. |
| **Dependency scanning** | ✅ `pip-audit` (backend) and `npm audit` (frontend) run in CI on every push. See `.github/workflows/test.yml`. |
| **Secret management** | ✅ `SECRET_KEY` no longer has a hardcoded fallback. ✅ DB credentials no longer have hardcoded fallbacks. |

---

## IX. PERFORMANCE OPTIMIZATIONS

| Area | Status | Detail |
|------|--------|--------|
| **Query optimization** | ✅ Strong | Indexes are well-designed on `Listing`. Messaging `InboxView` annotates last message data via `Subquery`. `Listing.get_primary_image()` now accepts a `prefetched_images` parameter to avoid N+1. |
| **Caching** | ✅ Strong | Redis-backed `CACHES` configuration. Targeted low-level caching on homepage stats, agent details, filter options, search suggestions, and geocoding. Signal-based automatic invalidation in `apps/core/signals.py` and `apps/agents/signals.py`. |
| **Static files** | ✅ Nginx serves with 30-day expiry | No CDN |
| **Image optimization** | ✅ `django-imagekit` generates thumbnails, medium, large + WebP variants with watermark | Celery task processes images async |
| **DB connection pooling** | ✅ `CONN_MAX_AGE=600` | Persistent connections enabled. `Listing.save()` and `ListingImage.save()` optimized to use `values_list()` instead of full `objects.get()`. |
| **Async views** | ❌ None | Django 5.2 supports async views, but all views are synchronous |
| **Pagination** | ✅ DRF page size 20; web views use Django pagination | Large datasets handled |

---

## X. DOCUMENTATION & CONVENTIONS

| Aspect | Status |
|--------|--------|
| **Code style enforcement** | ❌ No `black`, `ruff`, `flake8`, `isort`, or pre-commit hooks detected |
| **Docstrings** | Mixed — some modules have Google-style docstrings; many FBVs lack them |
| **Type hints** | ❌ None detected |
| **mypy / django-stubs** | ❌ Not installed |
| **README** | Comprehensive setup instructions, but some sections are aspirational (e.g., "social login options" not implemented) |
| **ADRs** | ❌ None |
| **API docs** | ❌ None |

**Notable documentation in `docs/`:**
n- `VPS_DEPLOYMENT_GUIDE.md`
- `TESTING_GUIDE.md`
- `SECURITY_AUDIT_REPORT.md`
- `MONOREPO_SETUP_GUIDE.md`
- `INTERNATIONALIZATION.md`
- `MOBILE_APP_GUIDE.md` — Development, EAS Build, and deployment to app stores

---

## XI. ANTI-PATTERNS & TECHNICAL DEBT

| Issue | Severity | Location | Recommended Fix |
|-------|----------|----------|-----------------|
| **Empty `listings/models.py`** | ✅ Fixed | `apps/listings/models.py` | Models migrated from `core` to `listings`; `core/models.py` is now a stub |
| **Dual profile system** | ✅ Fixed | `accounts.Profile` + `agents.AgentProfile` | Agent fields (`license_number`, `specialties`, `languages`) moved exclusively to `AgentProfile` |
| **Business logic in views** | 🟡 Medium | Many FBVs (e.g., `api_properties`, `search_suggestions`) | Extract query building to `selectors.py` or service functions |
| **Global script anti-pattern** | 🟡 Medium | 15+ templates duplicate `fetch` and `getCookie` | Create a small ES module bundle or at least consolidate into `main.js` |
| **`CORS_ALLOW_ALL_ORIGINS = True`** | ✅ Fixed | `settings.py` | Changed default to `False`; developers must explicitly set `True` in `.env` for local dev |
| **No Redis cache backend** | ✅ Fixed | `settings.py` | Configured `django.core.cache.backends.redis.RedisCache` |
| **InMemoryChannelLayer in production** | ✅ Fixed | `settings.py` | Replaced with `channels_redis.core.RedisChannelLayer` |
| **Missing `CONN_MAX_AGE`** | ✅ Fixed | `settings.py` | Added `CONN_MAX_AGE = config('CONN_MAX_AGE', default=600, cast=int)` for persistent connections |
| **Hardcoded `SECRET_KEY` fallback** | ✅ Fixed | `settings.py` | `SECRET_KEY = config('SECRET_KEY')` with no default |
| **DB credentials hardcoded fallbacks** | ✅ Fixed | `settings.py` | Removed all hardcoded defaults; only `POSTGRES_PORT` retains safe default `'5432'` |
| **Empty test files** | ✅ Fixed | `tests/` | Deleted `test_accounts_views_extended.py`, `test_agents_views_extended.py`, `test_listing_create_view_new.py` |
| **`utils/middleware.py` is empty** | ✅ Fixed | `utils/` | Removed empty `middleware.py` |
| **No API documentation** | 🟡 Medium | Project-wide | Add `drf-spectacular` or `drf-yasg` for OpenAPI docs |
| **X-Frame-Options conflict** | ✅ Fixed | `nginx/nginx.prod.conf` | Changed Nginx header from `SAMEORIGIN` to `DENY` to match Django setting |
| **No dependency scanning** | ✅ Fixed | CI/CD | `pip-audit` + `npm audit` jobs added to `.github/workflows/test.yml` |
| **No file upload virus scanning** | ✅ Fixed | `utils/validators.py` | ClamAV `scan_file_for_viruses()` integrated into upload validators and views |
| **Messaging XSS vulnerability** | ✅ Fixed | `static/js/pages/messaging-inbox.js` | Added `escapeHtml()` before `.innerHTML` insertion |
| **Messaging email PII leak** | ✅ Fixed | `apps/messaging/views.py` | Removed `email` from `search_users` JSON; disabled email search |
| **Messaging no rate limiting** | ✅ Fixed | `apps/messaging/views.py`, `consumers.py` | 30/min HTTP, 60/min WebSocket via Django cache |
| **Messaging no pagination** | ✅ Fixed | `apps/messaging/views.py` | `ThreadView` loads last 50 messages; `?page=N` for older |
| **`Thread.get_last_message()` N+1** | ✅ Fixed | `apps/messaging/views.py` | `InboxView` annotates via `Subquery` |
| **`Message.save()` full thread save** | ✅ Fixed | `apps/messaging/models.py` | Uses `Thread.objects.filter(pk=...).update()` |
| **Messaging soft-delete inconsistency** | ✅ Fixed | `apps/messaging/views.py`, `models.py` | `delete_thread` uses `deleted_by_*` flags; querysets updated |
| **`Listing.save()` extra DB query** | ✅ Fixed | `apps/listings/models.py` | Uses `.values_list('slug', flat=True).first()` instead of full `objects.get()` |
| **`ListingImage.save()` extra DB query** | ✅ Fixed | `apps/listings/models.py` | Uses `.values_list('image_file', flat=True).first()` instead of full `objects.get()` |
| **No code quality tooling** | 🟡 Medium | Project-wide | No `black`, `ruff`, `flake8`, `isort`, `mypy`, or pre-commit hooks |
| **No type hints** | 🟡 Medium | Project-wide | Absent across backend |
| **Missing JS cache busting** | ✅ Fixed | All templates | Added `?v=1.0.1` to all `<script src="{% static 'js/...` tags across 35 templates |
| **CSP Bootstrap CDN violations** | ✅ Fixed | `FreeRealEstate/settings.py` | Added `https://cdn.jsdelivr.net` to `CSP_CONNECT_SRC` for source map compatibility |
| **Search page empty results** | ✅ Fixed | `static/css/pages/search.css`, `templates/apps/search/search.html` | Removed conflicting `.view-container { display: none }` CSS; added `d-none` to view containers for JS toggling |
| **Grid view broken layout** | ✅ Fixed | `static/css/components/cards.css` | Removed legacy `#gridView` CSS rules that interfered with Bootstrap `row-cols-*` gutters |
| **Docker build context too large** | ✅ Fixed | `.dockerignore` | Added `mobile/`, `.testvenv/`, `node_modules/` — reduced context from ~7 GB to ~200 MB |
| **Index page hero banner** | ✅ Fixed | `templates/apps/listings/index.html`, `static/css/pages/home.css` | Removed redundant full-page hero banner; search form now sits at top of page |
| **No `django-filter`** | 🟢 Low | DRF views | Filtering done manually with `Q()` objects |

---

## XII. ONBOARDING ROADMAP

### Step 1: Environment Setup

```bash
# Clone and enter directory
cd FreeRealEstate

# Create virtual environment (Python 3.11+ recommended)
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env: set SECRET_KEY, DEBUG=True, database credentials
```

### Step 2: Database & Static Files

```bash
# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Collect static
python manage.py collectstatic

# Generate fake data (optional but recommended for local dev)
python manage.py generate_fake_data --users 20 --agents 5 --listings 50
```

### Step 3: Run the Development Stack

**Option A — Native:**
```bash
python manage.py runserver
# In separate terminals:
celery -A FreeRealEstate worker --loglevel=info
celery -A FreeRealEstate beat --loglevel=info
```

**Option B — Docker (recommended):**
```bash
docker-compose up --build
```

The Docker Compose stack includes PostgreSQL, Redis, Daphne (web), Celery worker, and Celery beat.

### Step 4: Run the Test Suite

```bash
# Run all tests with coverage
pytest

# Or via custom management command
python manage.py run_tests --parallel=4

# Run specific app tests
python manage.py test tests.test_listings_views
```

Coverage threshold is **80%**; HTML report generated in `htmlcov/`.

### Step 5: Mobile App (Optional)

```bash
cd mobile
npm install
npx expo start
```

Configure `EXPO_PUBLIC_API_URL` in `.env` to point to your Django backend (use ngrok for physical device testing).

### Key Areas to Explore First (By Priority)

| Priority | Area | Files to Read |
|----------|------|---------------|
| 1 | **Settings & URLs** | `FreeRealEstate/settings.py`, `urls.py` |
| 2 | **User & Auth** | `apps/accounts/models.py`, `backends.py`, `views.py` |
| 3 | **Listings (in `core`)** | `apps/core/models.py`, `apps/listings/views.py` |
| 4 | **Messaging & WebSockets** | `apps/messaging/models.py`, `consumers.py`, `routing.py` |
| 5 | **Celery Tasks** | `apps/core/tasks.py`, `apps/notifications/tasks.py` |
| 6 | **Custom Utilities** | `utils/mixins.py`, `utils/decorators.py`, `utils/helpers.py` |
| 7 | **Mobile API** | `apps/accounts/views.py` (API section), `mobile/config/api.ts` |
| 8 | **Tests & Factories** | `tests/factories*.py`, `test_listings_views.py` |

### Common Debugging Commands

```bash
# Check Celery task registration
celery -A FreeRealEstate inspect registered

# Test Redis connection
celery -A FreeRealEstate call apps.core.tasks.test_redis_connection

# Verify WebSocket routing
python -c "from apps.messaging.routing import websocket_urlpatterns; print(websocket_urlpatterns)"

# Generate ImageKit cached images manually
python manage.py generate_cached_images --regenerate

# Translation management
python manage.py create_translations stats
python manage.py compilemessages
```

---

## APPENDIX: UNVERIFIED / UNANALYZABLE AREAS

The following areas were either inaccessible during analysis or require runtime inspection to verify:

1. **Runtime behavior of WebSocket consumers** under load — `RedisChannelLayer` is now configured, but load testing under multi-process conditions has not been performed.
2. **Exact production environment** — `.env` files are gitignored; production values inferred from `.env.example` and `nginx.prod.conf`.
3. **Performance of `search_text` full-text search** at scale — no `EXPLAIN ANALYZE` results available.
4. **Third-party integrations** — Google Maps geocoding referenced in helpers but no API key configuration found.
5. **Complete template coverage** — only representative templates were inspected; edge-case templates may contain additional inline scripts or patterns.

---

*Document generated from exhaustive static analysis of the FreeRealEstate / SilaLingo codebase. Flag any discrepancies found during runtime verification.*
