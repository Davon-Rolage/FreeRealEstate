from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Count, Avg, Q
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth.mixins import UserPassesTestMixin
from django.core.paginator import Paginator
from django.conf import settings
from django.utils import translation
from django.urls import reverse
import markdown
import json

from django.core.cache import cache
from django.core.management import call_command
from io import StringIO
from apps.listings.models import PropertyType, Availability, Listing, PropertyFeature
from apps.accounts.models import User
from utils.helpers import get_client_ip, send_email_notification
from utils.cache_utils import (
    home_stats_cache_key,
    home_featured_cache_key,
    property_types_cache_key,
    CACHE_TTL_MEDIUM,
    CACHE_TTL_LONG,
)


class HomeView(TemplateView):
    """Home page view with Redis-cached statistics"""
    template_name = 'apps/listings/index.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Try to get cached stats (expensive aggregate queries)
        stats = cache.get(home_stats_cache_key())
        if stats is None:
            stats = {
                'total_listings': Listing.objects.filter(is_active=True).count(),
                'total_agents': User.objects.filter(is_agent=True, is_active=True).count(),
            }
            cache.set(home_stats_cache_key(), stats, CACHE_TTL_MEDIUM)
        
        # Featured listings are fast (LIMIT 6 + indexed), but still cacheable
        featured = cache.get(home_featured_cache_key())
        if featured is None:
            featured = list(
                Listing.objects.filter(is_active=True, is_featured=True)
                .select_related('user', 'property_type', 'availability')
                .prefetch_related('images')[:6]
            )
            cache.set(home_featured_cache_key(), featured, CACHE_TTL_MEDIUM)
        
        # Property types with counts (annotation is expensive)
        property_types = cache.get(property_types_cache_key())
        if property_types is None:
            property_types = list(
                PropertyType.objects.annotate(
                    listing_count=Count('listing', filter=Q(listing__is_active=True))
                )
            )
            cache.set(property_types_cache_key(), property_types, CACHE_TTL_LONG)
        
        context.update({
            **stats,
            'featured_listings': featured,
            'property_types': property_types,
        })
        
        return context


class AboutView(TemplateView):
    """About page view"""
    template_name = 'apps/core/about.html'


class ContactView(TemplateView):
    """Contact page view"""
    template_name = 'apps/core/contact.html'
    
    def post(self, request, *args, **kwargs):
        # Handle contact form submission
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        # Send email notification
        from utils.helpers import send_email_notification
        send_email_notification(
            subject=f'Contact Form: {subject}',
            message=f'From: {name} ({email})\n\n{message}',
            recipient_list=[settings.CONTACT_EMAIL]
        )
        
        messages.success(request, 'Your message has been sent successfully!')
        return redirect('core:contact')


class FAQView(TemplateView):
    """FAQ page view"""
    template_name = 'apps/core/faq.html'


class TermsView(TemplateView):
    """Terms and conditions view"""
    template_name = 'apps/core/terms.html'


class PrivacyView(TemplateView):
    """Privacy policy view"""
    template_name = 'apps/core/privacy.html'


class ChangelogView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    """Changelog view - staff only"""
    template_name = 'apps/core/changelog.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, "Access denied. Staff privileges required.")
            return redirect('core:home')
        return redirect('accounts:login')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Read and parse CHANGELOG.md
        changelog_path = settings.BASE_DIR / 'CHANGELOG.md'
        try:
            with open(changelog_path, 'r', encoding='utf-8') as f:
                changelog_content = f.read()
            
            # Split the content to separate Planned Features
            sections = changelog_content.split('## Planned Features')
            
            # Main changelog content (everything before Planned Features)
            main_content = sections[0]
            
            # Parse main content to HTML
            context['changelog_html'] = markdown.markdown(
                main_content,
                extensions=['nl2br', 'fenced_code', 'tables']
            )
            
            # Parse Planned Features if it exists
            if len(sections) > 1:
                planned_features = sections[1]
                context['planned_features_html'] = markdown.markdown(
                    planned_features,
                    extensions=['nl2br', 'fenced_code', 'tables']
                )
            else:
                context['planned_features_html'] = ''
                
        except FileNotFoundError:
            context['changelog_html'] = '<p>Changelog file not found.</p>'
            context['planned_features_html'] = ''
        
        return context


class PropertyTypesView(ListView):
    """List all property types"""
    model = PropertyType
    template_name = 'apps/core/property_types.html'
    context_object_name = 'property_types'
    
    def get_queryset(self):
        return PropertyType.objects.annotate(
            listing_count=Count('listing', filter=Q(listing__is_active=True))
        ).order_by('name')


class PropertyTypeDetailView(DetailView):
    """Detail view for property type"""
    model = PropertyType
    template_name = 'apps/core/property_type_detail.html'
    context_object_name = 'property_type'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        property_type = self.get_object()
        
        context['listings'] = Listing.objects.filter(
            property_type=property_type,
            is_active=True
        ).select_related('user').prefetch_related('images')[:12]
        
        return context


# AJAX Views
@login_required
@require_POST
def track_property_view(request, listing_id):
    """Track property view for analytics"""
    try:
        listing = get_object_or_404(Listing, id=listing_id, is_active=True)
        
        # Create or update view tracking
        from apps.analytics.models import PropertyView
        PropertyView.objects.create(
            listing=listing,
            user=request.user,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return JsonResponse({
            'success': True,
            'view_count': listing.view_count
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def save_property_search(request):
    """Save a property search"""
    try:
        search_params = json.loads(request.body)
        search_name = search_params.get('name', 'Saved Search')
        
        from apps.search.models import SavedSearch
        saved_search = SavedSearch.objects.create(
            user=request.user,
            name=search_name,
            search_params=search_params,
            email_alerts=search_params.get('email_alerts', False)
        )
        
        return JsonResponse({
            'success': True,
            'search_id': saved_search.id,
            'message': 'Search saved successfully'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


def api_property_types(request):
    """API endpoint for property types"""
    if request.method == 'GET':
        property_types = PropertyType.objects.all()
        data = [
            {
                'id': pt.id,
                'name': pt.name,
                'description': pt.description,
                'icon': pt.icon
            }
            for pt in property_types
        ]
        return JsonResponse({'property_types': data})
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


def api_availabilities(request):
    """API endpoint for availability types"""
    if request.method == 'GET':
        availabilities = Availability.objects.all()
        data = [
            {
                'id': av.id,
                'name': av.name,
                'description': av.description
            }
            for av in availabilities
        ]
        return JsonResponse({'availabilities': data})
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


class MobileAppView(TemplateView):
    """Mobile App download page view"""
    template_name = 'apps/core/mobile_app.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'android_apk_url': '/static/mobile/FreeRealEstate-v1.0.0.apk',
            'app_version': '1.0.0',
            'release_date': 'January 2026',
        })
        return context


def switch_language(request):
    """Switch language view"""
    if request.method == 'GET':
        language_code = request.GET.get('language', 'en')
        
        # Validate language code
        if language_code in dict(settings.LANGUAGES).keys():
            # Activate language
            translation.activate(language_code)
            
            # Store language in session using the standard Django way
            request.session['django_language'] = language_code
            
            # Set response cookie
            response = redirect(request.GET.get('next', request.META.get('HTTP_REFERER', '/')))
            response.set_cookie(
                settings.LANGUAGE_COOKIE_NAME,
                language_code,
                max_age=settings.LANGUAGE_COOKIE_AGE,
                path=settings.LANGUAGE_COOKIE_PATH,
                domain=settings.LANGUAGE_COOKIE_DOMAIN,
                secure=settings.LANGUAGE_COOKIE_SECURE,
                httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
                samesite=settings.LANGUAGE_COOKIE_SAMESITE,
            )
            return response
    
    return redirect('/')


# Admin Tools (superuser only)
class SuperuserRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure only superusers can access the view"""
    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return super().handle_no_permission()


class AdminToolsView(SuperuserRequiredMixin, TemplateView):
    """Admin web tools for running management commands"""
    template_name = 'apps/core/admin_tools.html'

    TOOLS = [
        {
            'id': 'collectstatic',
            'name': 'Collect Static Files',
            'description': 'Run collectstatic to gather static files into STATIC_ROOT. Fixes missing JS/CSS in production.',
            'command': 'collectstatic',
            'args': ['--noinput', '--clear'],
            'dangerous': False,
        },
        {
            'id': 'flush_redis_cache',
            'name': 'Flush Redis Cache',
            'description': 'Clear Django cache and optionally all Redis keys. Use when stale cache causes issues.',
            'command': 'flush_redis_cache',
            'args': [],
            'dangerous': True,
        },
        {
            'id': 'generate_cached_images',
            'name': 'Generate Cached Images',
            'description': 'Generate imagekit cached thumbnails and webp variants for all listing images.',
            'command': 'generate_cached_images',
            'args': [],
            'dangerous': False,
        },
        {
            'id': 'run_maintenance',
            'name': 'Run Maintenance Tasks',
            'description': 'Schedule Celery maintenance tasks: image optimization, index update, cleanup, backup, sitemap.',
            'command': 'run_maintenance',
            'args': ['--task=all'],
            'dangerous': False,
        },
        {
            'id': 'migrate',
            'name': 'Run Migrations',
            'description': 'Apply pending database migrations.',
            'command': 'migrate',
            'args': [],
            'dangerous': False,
        },
        {
            'id': 'clear_sessions',
            'name': 'Clear Expired Sessions',
            'description': 'Remove expired sessions from the database.',
            'command': 'clearsessions',
            'args': [],
            'dangerous': False,
        },
    ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tools'] = self.TOOLS
        return context

    def post(self, request, *args, **kwargs):
        import json
        tool_id = request.POST.get('tool_id')
        if not tool_id:
            return JsonResponse({'success': False, 'error': 'No tool specified'}, status=400)

        tool = None
        for t in self.TOOLS:
            if t['id'] == tool_id:
                tool = t
                break

        if not tool:
            return JsonResponse({'success': False, 'error': 'Unknown tool'}, status=400)

        out = StringIO()
        err = StringIO()
        try:
            call_command(
                tool['command'],
                *tool['args'],
                stdout=out,
                stderr=err,
            )
            output = out.getvalue()
            error_output = err.getvalue()
            return JsonResponse({
                'success': True,
                'output': output,
                'errors': error_output,
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e),
                'output': out.getvalue(),
                'errors': err.getvalue(),
            }, status=500)
