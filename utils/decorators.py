from functools import wraps
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.core.cache import cache
import time


def ajax_required(view_func):
    """Decorator to ensure request is AJAX"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'This request requires AJAX.'}, status=400)
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def agent_required(view_func):
    """Decorator to ensure user is an agent"""
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_agent:
            messages.error(request, "You need to be an agent to access this page.")
            return redirect('listings:index')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def superuser_required(view_func):
    """Decorator to ensure user is a superuser"""
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_superuser:
            messages.error(request, "You need to be an administrator to access this page.")
            return redirect('listings:index')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def verified_agent_required(view_func):
    """Decorator to ensure user is a verified agent"""
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_agent:
            messages.error(request, "You need to be an agent to access this page.")
            return redirect('listings:index')
        
        try:
            from apps.agents.models import AgentProfile
            agent_profile = request.user.agent_profile
            if not agent_profile.is_verified:
                messages.error(request, "Your agent profile needs to be verified to access this page.")
                return redirect('agents:dashboard')
        except AgentProfile.DoesNotExist:
            messages.error(request, "Please complete your agent profile first.")
            return redirect('agents:profile_create')
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def owner_required(model_class, field_name='user'):
    """Decorator to ensure user owns the object"""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            # Get the object ID from URL parameters
            obj_id = kwargs.get('pk') or kwargs.get('id')
            if not obj_id:
                messages.error(request, "Object ID not found.")
                return redirect('listings:index')
            
            try:
                obj = model_class.objects.get(pk=obj_id)
                owner = getattr(obj, field_name)
                
                if owner != request.user and not request.user.is_superuser:
                    messages.error(request, "You don't have permission to access this item.")
                    return redirect('listings:index')
                
                # Add the object to the view kwargs
                kwargs['object'] = obj
                return view_func(request, *args, **kwargs)
                
            except model_class.DoesNotExist:
                messages.error(request, "Object not found.")
                return redirect('listings:index')
        
        return _wrapped_view
    return decorator


def cache_page(timeout, key_prefix=None):
    """Decorator to cache view responses"""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix or view_func.__name__}_{request.get_full_path()}"
            
            # Try to get from cache
            response = cache.get(cache_key)
            if response is not None:
                return response
            
            # Execute view and cache result
            response = view_func(request, *args, **kwargs)
            cache.set(cache_key, response, timeout)
            
            return response
        return _wrapped_view
    return decorator


def rate_limit(max_requests=100, window=3600, key_func=None):
    """Decorator to rate limit requests"""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # Generate rate limit key
            if key_func:
                rate_key = key_func(request)
            else:
                rate_key = f"rate_limit_{get_client_ip(request)}"
            
            # Get current request count
            current_time = int(time.time())
            window_start = current_time - window
            
            # Use cache to store request timestamps
            requests_key = f"{rate_key}_requests"
            requests = cache.get(requests_key, [])
            
            # Remove old requests outside the window
            requests = [req_time for req_time in requests if req_time > window_start]
            
            # Check if limit exceeded
            if len(requests) >= max_requests:
                return JsonResponse({
                    'error': 'Rate limit exceeded. Please try again later.'
                }, status=429)
            
            # Add current request
            requests.append(current_time)
            cache.set(requests_key, requests, window)
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def require_post(view_func):
    """Decorator to require POST method"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.method != 'POST':
            return JsonResponse({'error': 'POST method required.'}, status=405)
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def prevent_double_submit(view_func):
    """Decorator to prevent double form submission"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.method == 'POST':
            submit_key = f"submit_{request.user.id}_{request.POST.get('form_id', 'default')}"
            
            if cache.get(submit_key):
                messages.error(request, "Form already submitted. Please wait.")
                return redirect(request.get_full_path())
            
            # Set submission flag
            cache.set(submit_key, True, 30)  # 30 second lock
        
        response = view_func(request, *args, **kwargs)
        
        # Clear submission flag after successful processing
        if request.method == 'POST' and hasattr(response, 'status_code') and response.status_code in [200, 302]:
            submit_key = f"submit_{request.user.id}_{request.POST.get('form_id', 'default')}"
            cache.delete(submit_key)
        
        return response
    return _wrapped_view


def log_activity(activity_type):
    """Decorator to log user activities"""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # Execute the view
            response = view_func(request, *args, **kwargs)
            
            # Log activity if successful
            if request.user.is_authenticated and hasattr(response, 'status_code') and response.status_code in [200, 302]:
                from apps.notifications.models import Notification
                from django.contrib.contenttypes.models import ContentType
                
                # Create activity log (you can customize this)
                print(f"Activity logged: {activity_type} by {request.user.email}")
            
            return response
        return _wrapped_view
    return decorator


def maintenance_mode(view_func):
    """Decorator to show maintenance page"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # Check if maintenance mode is enabled
        from django.conf import settings
        
        if getattr(settings, 'MAINTENANCE_MODE', False):
            if not (request.user.is_authenticated and request.user.is_superuser):
                return JsonResponse({
                    'error': 'Site is under maintenance. Please try again later.'
                }, status=503)
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def validate_recaptcha(view_func):
    """Decorator to validate reCAPTCHA"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.method == 'POST':
            recaptcha_token = request.POST.get('g-recaptcha-response')
            
            if not recaptcha_token:
                return JsonResponse({'error': 'reCAPTCHA validation failed.'}, status=400)
            
            # Validate reCAPTCHA (you'll need to implement this)
            if not validate_recaptcha_token(recaptcha_token):
                return JsonResponse({'error': 'reCAPTCHA validation failed.'}, status=400)
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def ssl_required(view_func):
    """Decorator to require SSL"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.is_secure():
            from django.conf import settings
            if getattr(settings, 'FORCE_SSL', False):
                ssl_url = request.build_absolute_uri(request.get_full_path()).replace('http://', 'https://')
                return redirect(ssl_url)
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# Helper functions
def get_client_ip(request):
    """Get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def validate_recaptcha_token(token):
    """Validate reCAPTCHA token (implementation needed)"""
    # This is a placeholder - you'll need to implement actual reCAPTCHA validation
    # using the Google reCAPTCHA API
    return True


# Class-based decorator support
def class_decorator(decorator):
    """Convert function decorator to class method decorator"""
    def wrapper(cls):
        for name, method in cls.__dict__.items():
            if callable(method):
                setattr(cls, name, decorator(method))
        return cls
    return wrapper


# Method decorators for class-based views
def method_decorator(decorator):
    """Decorator for class-based view methods"""
    def _decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            return decorator(func)(self.request, *args, **kwargs)
        return wrapper
    return _decorator


# Example usage:
# @ajax_required
# @login_required
# def my_ajax_view(request):
#     return JsonResponse({'success': True})

# @agent_required
# def agent_only_view(request):
#     return render(request, 'agent_template.html')

# @owner_required(Listing)
# def edit_listing(request, pk, object=None):
#     listing = object
#     return render(request, 'edit_listing.html', {'listing': listing})
