import os
from pathlib import Path

from celery.schedules import crontab
from decouple import config
from FreeRealEstate.secrets import read_secret
from django.contrib.messages import constants as messages

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = read_secret(
    'SECRET_KEY', 'secret_key', default=config('SECRET_KEY', default='')
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = config('DEBUG', default=False, cast=bool)

ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=lambda v: [s.strip() for s in v.split(',')])
CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', cast=lambda v: [s.strip() for s in v.split(',')])

SITE_URL = config('SITE_URL')

# Redis configuration (used for cache, Channels, and Celery)
REDIS_URL = config('REDIS_URL')

BRAND_NAME = config('BRAND_NAME')

CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', cast=lambda v: [s.strip() for s in v.split(',')])

# Default False for security; set CORS_ALLOW_ALL_ORIGINS=True in .env only for local dev
CORS_ALLOW_ALL_ORIGINS = config('CORS_ALLOW_ALL_ORIGINS', default=False, cast=bool)

# Allow ngrok skip browser warning header
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
    'ngrok-skip-browser-warning',
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sitemaps',
    
    # Third-party
    'channels',
    'rest_framework',
    'corsheaders',
    'rest_framework.authtoken',
    'crispy_forms',
    'crispy_bootstrap5',
    'hijack',
    'hijack.contrib.admin',
    'django_extensions',
    'debug_toolbar',
    'imagekit',
    'csp',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    
    # Local Apps
    'apps.accounts',
    'apps.core',
    'apps.listings',
    'apps.agents',
    'apps.search',
    'apps.favorites',
    'apps.messaging',
    'apps.notifications',
]

TESTING = config('TESTING', default=False, cast=bool)

MIDDLEWARE = [
    'csp.middleware.CSPMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'hijack.middleware.HijackUserMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
]

if DEBUG and not os.environ.get('TESTING'):
    INSTALLED_APPS = ['daphne', *INSTALLED_APPS]
    MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
else:
    INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'debug_toolbar']

ROOT_URLCONF = 'FreeRealEstate.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
                'apps.messaging.context_processors.unread_messages_count',
                'apps.core.context_processors.brand_name',
                'apps.core.context_processors.google_oauth',
            ],
        },
    },
]

WSGI_APPLICATION = 'FreeRealEstate.wsgi.application'
ASGI_APPLICATION = 'FreeRealEstate.asgi.application'

# Channels configuration
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [config('REDIS_URL', default='redis://redis:6379/0')],
        },
    },
}

# Caching configuration (Redis)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': config('REDIS_URL', default='redis://redis:6379/0'),
    }
}


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB'),
        'USER': os.environ.get('POSTGRES_USER'),
        'HOST': os.environ.get('POSTGRES_HOST'),
        'PASSWORD': read_secret(
            'POSTGRES_PASSWORD',
            'db_password',
            default=os.environ.get('POSTGRES_PASSWORD', '') or '',
        ),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
        'CONN_MAX_AGE': config('CONN_MAX_AGE', default=60, cast=int),
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Bangkok'

USE_I18N = True

USE_TZ = True

LANGUAGES = [
    ('en', 'English'),
    ('th', 'ไทย'),
    ('ru', 'Русский'),
    ('zh', '中文'),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Crispy Forms
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Django REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# Email Configuration
# Use console backend for development (prints emails to terminal)
# Switch to smtp backend for production with valid credentials
if TESTING:
    EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
else:
    EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_USE_SSL = config('EMAIL_USE_SSL', default=False, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@example.com')
CONTACT_EMAIL = config('CONTACT_EMAIL', default='support@example.com')

# ClamAV Virus Scanning (optional - set CLAMAV_HOST to enable)
CLAMAV_HOST = config('CLAMAV_HOST', default='')
CLAMAV_PORT = config('CLAMAV_PORT', default=3310, cast=int)

# Security Settings
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True

# Content Security Policy
CSP_DEFAULT_SRC = ("'self'",)
CSP_SCRIPT_SRC = ("'self'", "https://cdn.jsdelivr.net", "https://umami.wordwagon.cloud")
CSP_STYLE_SRC = ("'self'", "https://cdn.jsdelivr.net")
CSP_IMG_SRC = ("'self'", "data:", "https:", "blob:")
CSP_FONT_SRC = ("'self'", "https://cdn.jsdelivr.net")
CSP_CONNECT_SRC = ("'self'", "wss:", "ws:", "https://cdn.jsdelivr.net", "https://umami.wordwagon.cloud")
CSP_FRAME_SRC = ("'none'",)
CSP_BASE_URI = ("'self'",)
CSP_FORM_ACTION = ("'self'",)
CSP_INCLUDE_NONCE_IN = []  # Strict mode: no inline scripts/styles allowed

# File Upload Settings
FILE_UPLOAD_MAX_MEMORY_SIZE = 6291456  # 6MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 6291456  # 6MB

# Login/Logout URLs
LOGIN_URL = 'account_login'
LOGIN_REDIRECT_URL = 'listings:index'
LOGOUT_REDIRECT_URL = 'listings:index'

# Authentication backends
AUTHENTICATION_BACKENDS = [
    'apps.accounts.backends.EmailOrUsernameBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

# Message tags for Bootstrap compatibility
MESSAGE_TAGS = {
    messages.DEBUG: 'secondary',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'danger',
}

# Django Debug Toolbar (only in DEBUG mode)
INTERNAL_IPS = [
    '127.0.0.1',
    'localhost',
]

DEBUG_TOOLBAR_CONFIG = {
    'SHOW_TOOLBAR_CALLBACK': lambda request: DEBUG,
}

# Celery Configuration
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default='redis://redis:6379/0')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default='redis://redis:6379/0')

CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

CELERY_BEAT_SCHEDULE = {
    'create-backup': {
        'task': 'apps.notifications.tasks.create_backup',
        'schedule': 86400.0,  # Daily at midnight
    },
    'cleanup-sessions': {
        'task': 'apps.notifications.tasks.cleanup_old_sessions',
        'schedule': 86400.0,  # Daily at 2 AM
    },
    'cleanup-expired-tokens': {
        'task': 'apps.core.tasks.cleanup_expired_tokens',
        'schedule': 21600.0,  # Every 6 hours
    },
    'rotate-featured': {
        'task': 'apps.notifications.tasks.rotate_featured_properties',
        'schedule': 3600.0,  # Hourly
    },
    'generate-sitemap': {
        'task': 'apps.notifications.tasks.generate_sitemap',
        'schedule': 86400.0,  # Daily
    },
    'send-saved-search-alerts': {
        'task': 'apps.core.tasks.send_saved_search_alerts',
        'schedule': crontab(hour=9, minute=0),  # Daily at 9 AM
    },
    'optimize-images': {
        'task': 'apps.notifications.tasks.optimize_property_images',
        'schedule': crontab(hour=2, minute=0, day_of_week=0),  # Sunday 2 AM
    },
}

if config('CELERY_TEST_TASKS', default=False, cast=bool):
    CELERY_BEAT_SCHEDULE.update({
        'log-heartbeat': {
            'task': 'apps.core.tasks.log_heartbeat',
            'schedule': 10.0,
        },
    })

# Django Hijack Configuration
HIJACK_PERMISSION_CHECK = 'apps.accounts.hijack_permissions.hijack_permission_check'
HIJACK_LOGOUT_ON_ACCESS_DENIED = True
HIJACK_ALLOW_GET_REQUESTS = False
HIJACK_NOTIFY_ADMIN = False

# Django ImageKit Configuration
IMAGEKIT_DEFAULT_CACHEFILE_STRATEGY = 'imagekit.cachefiles.strategies.Optimistic'
IMAGEKIT_USE_MEMCACHED_SAFE_CACHE_KEY = True
IMAGEKIT_CACHE_TIMEOUT = 31536000  # 1 year
IMAGEKIT_DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'
HIJACK_DISPLAY_WARNING = False

# django-allauth Configuration
ACCOUNT_ADAPTER = 'apps.accounts.adapter.AccountAdapter'
SOCIALACCOUNT_ADAPTER = 'apps.accounts.adapter.SocialAccountAdapter'
ACCOUNT_LOGIN_METHODS = {'email', 'username'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'username*', 'password1*', 'password2*']
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_VERIFICATION = 'optional'
ACCOUNT_LOGIN_ON_EMAIL_CONFIRMATION = True
ACCOUNT_LOGIN_REDIRECT_URL = 'listings:index'
ACCOUNT_SIGNUP_REDIRECT_URL = 'accounts:dashboard'
ACCOUNT_LOGOUT_REDIRECT_URL = 'listings:index'
ACCOUNT_SESSION_REMEMBER = None
ACCOUNT_EMAIL_CONFIRMATION_AUTHENTICATED_REDIRECT_URL = 'accounts:dashboard'
ACCOUNT_CONFIRM_EMAIL_ON_GET = True

# Use custom allauth forms to preserve project-specific behaviors
ACCOUNT_FORMS = {
    'login': 'apps.accounts.forms.CustomAllauthLoginForm',
    'signup': 'apps.accounts.forms.CustomAllauthSignupForm',
    'reset_password': 'apps.accounts.forms.CustomAllauthResetPasswordForm',
}

SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_QUERY_EMAIL = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION = False
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = False
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_LOGIN_ON_GET = True

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'APP': {
            'client_id': config('GOOGLE_CLIENT_ID', default=''),
            'secret': config('GOOGLE_CLIENT_SECRET', default=''),
            'key': ''
        },
        'SCOPE': [
            'profile',
            'email',
        ],
        'AUTH_PARAMS': {
            'access_type': 'online',
        }
    }
}
