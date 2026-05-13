from django.conf import settings


def brand_name(request):
    return {
        'BRAND_NAME': settings.BRAND_NAME,
    }


def google_oauth(request):
    """Check if Google OAuth is configured."""
    return {
        'GOOGLE_OAUTH_AVAILABLE': bool(
            getattr(settings, 'SOCIALACCOUNT_PROVIDERS', {})
            .get('google', {})
            .get('APP', {})
            .get('client_id', '')
        ),
    }
