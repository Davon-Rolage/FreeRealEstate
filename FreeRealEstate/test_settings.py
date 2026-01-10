"""
Test settings for FreeRealEstate project.
Extends the main settings and overrides for testing.
"""
from pathlib import Path
import os

# Set TESTING flag before importing main settings
os.environ['TESTING'] = 'True'

# Import the main settings but we'll override DATABASES completely
from .settings import *  # noqa: F401,F403

# Override settings for testing
DEBUG = False  # Django sets this to False for tests anyway
TESTING = True

# Disable debug toolbar for tests
DEBUG_TOOLBAR = False

# Disable debug toolbar system check for tests
DEBUG_TOOLBAR_CONFIG['IS_RUNNING_TESTS'] = False

# Completely override DATABASES to avoid inheritance issues
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'frealestate',  # Hardcode to avoid env var issues
        'USER': 'postgres',
        'PASSWORD': 'postgres',
        'HOST': 'postgres',  # Use Docker service name directly
        'PORT': '5432',
    }
}

# Override MIDDLEWARE to exclude debug toolbar
MIDDLEWARE = [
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
]

# Use simple password hashing for faster tests
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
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
    'imagekit',  # Add imagekit for testing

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

# Remove debug toolbar if present
if 'debug_toolbar' in INSTALLED_APPS:
    INSTALLED_APPS.remove('debug_toolbar')

# Remove debug toolbar if present
# (Already handled by defining MIDDLEWARE above without it)

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
                'apps.messaging.context_processors.unread_messages_count',
            ],
        },
    },
]

# Use PostgreSQL for parallel testing support
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME', default='frealestate'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default='postgres'),
        'HOST': 'postgres',  # Use Docker service name directly
        'PORT': '5432',
    }
}

# Disable migrations for faster test runs
class DisableMigrations:
    def __contains__(self, item):
        return True
    
    def __getitem__(self, item):
        return None

MIGRATION_MODULES = DisableMigrations()

# Use a simple cache backend
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'test-cache',
    }
}

# Email backend for testing
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# Media files
MEDIA_ROOT = '/tmp/test_media'
STATIC_ROOT = '/tmp/test_static'

# Logging configuration for tests
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'filters': {
        'require_debug_false': {
            '()': 'django.utils.log.RequireDebugFalse',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
        'null': {
            'class': 'logging.NullHandler',
        },
    },
    'loggers': {
        'hijack': {
            'handlers': ['null'],
            'level': 'ERROR',  # Only show errors, not warnings
            'propagate': False,
        },
        'django': {
            'handlers': ['console'],
            'level': 'ERROR',  # Only show errors, not warnings
        },
        'django.request': {
            'handlers': ['null'],  # Suppress 404, 400, 403 errors during tests
            'level': 'ERROR',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['null'],  # Suppress security errors during tests
            'level': 'ERROR',
            'propagate': False,
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'ERROR',  # Only show errors at root level
    },
}

# Celery configuration for testing
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Channels configuration for testing
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    },
}

# Security settings for testing
SECURE_SSL_REDIRECT = False
SECURE_BROWSER_XSS_FILTER = False
SECURE_CONTENT_TYPE_NOSNIFF = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Simplify internationalization for tests
USE_I18N = False
USE_L10N = False
USE_TZ = False

# Disable haystack if present
HAYSTACK_CONNECTIONS = {
    'default': {
        'ENGINE': 'haystack.backends.simple_backend.SimpleEngine',
    },
}
