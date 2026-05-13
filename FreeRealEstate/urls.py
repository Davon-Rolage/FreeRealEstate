"""
URL configuration for FreeRealEstate project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.core.admin_site import admin_site
from django.conf.urls.i18n import i18n_patterns

urlpatterns = [
    path('admin/', admin.site.urls),
    path('fre-admin/', admin_site.urls),  # Custom admin site
    path('', include('apps.core.urls')),
    path('properties/', include('apps.listings.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('accounts/', include('allauth.urls')),
    path('agents/', include('apps.agents.urls')),
    path('search/', include('apps.search.urls')),
    path('favorites/', include('apps.favorites.urls')),
    path('messages/', include('apps.messaging.urls')),
    path('notifications/', include('apps.notifications.urls')),
    path('hijack/', include('hijack.urls', namespace='hijack')),
    path('i18n/', include('django.conf.urls.i18n')),
    # Note: n8n is handled directly by nginx, not Django
]

# Static and media files in development
if settings.DEBUG:
    from django.conf.urls.static import static
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns
    
    # Serve media files
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # Serve static files using Django's staticfiles server (collects from STATICFILES_DIRS)
    urlpatterns += staticfiles_urlpatterns()
    
    # Django Debug Toolbar (only if not testing)
    if not getattr(settings, 'TESTING', False):
        try:
            import debug_toolbar
            urlpatterns = [path('__debug__/', include(debug_toolbar.urls))] + urlpatterns
        except ImportError:
            # debug_toolbar not available, skip it
            pass

# Custom error handlers
handler404 = 'apps.listings.views.custom_404'
handler500 = 'apps.listings.views.custom_500'
handler403 = 'apps.listings.views.custom_403'
