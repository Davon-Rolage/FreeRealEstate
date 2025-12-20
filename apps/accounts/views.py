import json
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import LoginView, LogoutView, PasswordResetView, PasswordResetConfirmView
from django.contrib.sites.shortcuts import get_current_site
from django.core.mail import send_mail
from django.db.models import Sum, Q
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import redirect, get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse_lazy, reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, UpdateView, DetailView, TemplateView, View, ListView
from rest_framework import status, permissions
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .forms import CustomUserCreationForm, UserProfileUpdateForm
from .models import User, Profile
from .serializers import LoginSerializer, UserProfileSerializer, UserStatsSerializer
from .utils import record_failed_login, is_login_blocked, clear_failed_login_attempts, get_remaining_attempts

logger = logging.getLogger(__name__)


class CustomAuthenticationForm(AuthenticationForm):
    """Custom authentication form that accepts email or username"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Email or Username'
        self.fields['username'].widget.attrs.update({
            'autofocus': True,
            'placeholder': 'your@email.com or username'
        })


class CustomLoginView(LoginView):
    """Custom login view with remember me functionality and login attempt limiting"""
    template_name = 'apps/accounts/login.html'
    redirect_authenticated_user = True
    authentication_form = CustomAuthenticationForm
    
    def dispatch(self, request, *args, **kwargs):
        # Get client IP address
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
        
        # Get username from form if it's a POST request
        username = ''
        if request.method == 'POST':
            username = request.POST.get('username', '')
        
        # Check if login is blocked
        if username and is_login_blocked(username, ip_address):
            messages.error(
                request, 
                'Too many failed login attempts. Your account has been temporarily blocked for 24 hours. '
                'Please reset your password or try again later.'
            )
            return self.form_invalid(self.get_form())
        
        return super().dispatch(request, *args, **kwargs)
    
    def form_invalid(self, form):
        # Get client IP address
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = self.request.META.get('REMOTE_ADDR')
        
        username = form.cleaned_data.get('username', '')
        
        # Record failed login attempt
        if username:
            username_attempts, ip_attempts = record_failed_login(username, ip_address)
            remaining = get_remaining_attempts(username, ip_address)
            
            if remaining > 0:
                messages.error(
                    self.request, 
                    f'Invalid login credentials. {remaining} attempt{"s" if remaining != 1 else ""} remaining.'
                )
            else:
                messages.error(
                    self.request, 
                    'Too many failed login attempts. Your account has been temporarily blocked for 24 hours. '
                    'Please reset your password or try again later.'
                )
        else:
            messages.error(self.request, 'Invalid login credentials.')
        
        return super().form_invalid(form)
    
    def form_valid(self, form):
        # Get client IP address
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = self.request.META.get('REMOTE_ADDR')
        
        username = form.cleaned_data.get('username', '')
        
        # Clear failed login attempts on successful login
        if username:
            clear_failed_login_attempts(username, ip_address)
        
        remember_me = self.request.POST.get('remember_me')
        if not remember_me:
            self.request.session.set_expiry(0)  # Browser session
        else:
            self.request.session.set_expiry(1209600)  # 2 weeks
        
        # Check if account was just reactivated
        if self.request.session.pop('account_reactivated', False):
            messages.success(
                self.request, 
                f'Welcome back, {form.get_user().get_full_name() or form.get_user().email}! '
                'Your account has been reactivated.'
            )
        else:
            messages.success(self.request, f'Welcome back, {form.get_user().get_full_name() or form.get_user().email}!')
        
        return super().form_valid(form)
    
    def get_success_url(self):
        next_url = self.request.GET.get('next')
        if next_url:
            return next_url
        return reverse_lazy('listings:index')


class CustomLogoutView(LogoutView):
    """Custom logout view"""
    def dispatch(self, request, *args, **kwargs):
        messages.info(request, 'You have been logged out successfully.')
        return super().dispatch(request, *args, **kwargs)


class SignUpView(CreateView):
    """User registration view"""
    model = User
    form_class = CustomUserCreationForm
    template_name = 'apps/accounts/register.html'
    success_url = reverse_lazy('accounts:login')
    
    def form_valid(self, form):
        user = form.save(commit=False)
        
        # In development (DEBUG=True), activate immediately
        # In production (DEBUG=False), require email verification
        user.is_active = settings.DEBUG
        
        # Set is_agent based on account_type selection
        account_type = self.request.POST.get('account_type', 'user')
        user.is_agent = (account_type == 'agent')
        user.save()
        
        # Create user profile
        Profile.objects.create(user=user)
        
        # Send verification email (in production) or skip (in development)
        if not settings.DEBUG:
            self.send_verification_email(user)
            messages.success(
                self.request, 
                'Registration successful! Please check your email to verify your account.'
            )
        else:
            messages.success(
                self.request, 
                'Registration successful! You can now log in.'
            )
        
        return super().form_valid(form)
    
    def send_verification_email(self, user):
        """Send email verification link"""
        current_site = get_current_site(self.request)
        mail_subject = 'Activate Your Real Estate Platform Account'
        message = render_to_string('apps/accounts/email_verification.html', {
            'user': user,
            'domain': current_site.domain,
            'uid': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': default_token_generator.make_token(user),
        })
        
        send_mail(
            mail_subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )


class ActivateAccountView(View):
    """Activate user account from email link"""
    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None
        
        if user is not None and default_token_generator.check_token(user, token):
            user.is_active = True
            user.save()
            login(request, user)
            messages.success(request, 'Your account has been activated successfully!')
            return redirect('accounts:dashboard')
        else:
            messages.error(request, 'Activation link is invalid!')
            return redirect('accounts:login')


class ProfileView(LoginRequiredMixin, DetailView):
    """View and update user profile"""
    model = User
    template_name = 'apps/accounts/profile.html'
    context_object_name = 'profile_user'
    slug_url_kwarg = 'username'  # Tell DetailView to use 'username' from URL
    slug_field = 'username'  # Use username field for lookup
    
    def post(self, request, *args, **kwargs):
        """Handle profile update POST requests"""
        # Only allow editing of own profile
        if self.get_object() != request.user:
            messages.error(request, "You can only edit your own profile")
            return redirect('accounts:profile')
        
        try:
            # Update user fields
            user = request.user
            
            # Update basic user information
            # Update username if provided
            if 'username' in request.POST:
                new_username = request.POST.get('username', '').strip()
                if new_username and new_username != user.username:
                    # Check if username is already taken
                    if User.objects.filter(username=new_username).exclude(id=user.id).exists():
                        messages.error(request, 'Username is already taken!')
                        return HttpResponseRedirect(reverse('accounts:profile'))
                    user.username = new_username
            if 'first_name' in request.POST:
                user.first_name = request.POST.get('first_name', '').strip()
            if 'last_name' in request.POST:
                user.last_name = request.POST.get('last_name', '').strip()
            if 'phone_number' in request.POST:
                user.phone_number = request.POST.get('phone_number', '').strip()
            if 'bio' in request.POST:
                user.bio = request.POST.get('bio', '').strip()
            if 'location' in request.POST:
                user.location = request.POST.get('location', '').strip()
            
            user.save()
            
            # Update unified profile fields
            profile, created = Profile.objects.get_or_create(user=user)
            
            # Update basic profile fields
            if 'bio' in request.POST:
                profile.bio = request.POST.get('bio', '').strip()
            if 'location' in request.POST:
                profile.location = request.POST.get('location', '').strip()
            if 'website' in request.POST:
                profile.website = request.POST.get('website', '').strip()
            
            # Update notification settings
            if 'message_popup_notifications' in request.POST:
                profile.message_popup_notifications = request.POST.get('message_popup_notifications') == 'true'
            if 'email_notifications' in request.POST:
                profile.email_notifications = request.POST.get('email_notifications') == 'true'
            if 'preferred_language' in request.POST:
                profile.preferred_language = request.POST.get('preferred_language', 'en')
            
            profile.save()
            
            # Update agent profile if user is an agent
            if user.is_agent and hasattr(user, 'agent_profile'):
                agent_profile = user.agent_profile
                
                if 'license_number' in request.POST:
                    agent_profile.license_number = request.POST.get('license_number', '').strip()
                if 'specialties' in request.POST:
                    agent_profile.specialties = request.POST.get('specialties', '').strip()
                if 'languages' in request.POST:
                    agent_profile.languages = request.POST.get('languages', '').strip()
                if 'website' in request.POST:
                    agent_profile.website = request.POST.get('website', '').strip()
                if 'social_media' in request.POST:
                    agent_profile.social_media = request.POST.get('social_media', '').strip()
                
                # Update agency
                if 'agency' in request.POST:
                    agency_id = request.POST.get('agency')
                    if agency_id:
                        from apps.agents.models import Agency
                        try:
                            agency = Agency.objects.get(id=int(agency_id))
                            agent_profile.agency = agency
                        except (ValueError, Agency.DoesNotExist):
                            pass
                    else:
                        agent_profile.agency = None
                
                agent_profile.save()
            
            messages.success(request, 'Profile updated successfully!')
            
        except Exception as e:
            messages.error(request, f'Error updating profile: {str(e)}')
        
        # Redirect back to profile page
        return HttpResponseRedirect(reverse('accounts:profile'))
    
    def get_object(self):
        """Get the user object - either from URL username or logged-in user"""
        # Cache the object to avoid duplicate queries
        if not hasattr(self, '_cached_object'):
            # If username is in URL, get that user (viewing someone else's profile)
            if 'username' in self.kwargs:
                self._cached_object = get_object_or_404(User, username=self.kwargs['username'])
            # Otherwise, return logged-in user (viewing own profile)
            else:
                self._cached_object = self.request.user
        return self._cached_object
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get the user whose profile is being viewed
        profile_user = self.get_object()
        
        # Get or create unified profile - cache it to avoid duplicate queries
        profile, created = Profile.objects.get_or_create(user=profile_user)
        context['profile'] = profile
        context['is_own_profile'] = self.request.user == profile_user
        
        # Check block status between current user and profile user
        if self.request.user != profile_user:
            from .models import BlockedUser
            context['is_blocked'] = BlockedUser.objects.filter(
                blocker=self.request.user,
                blocked=profile_user
            ).exists()
            context['is_blocked_by'] = BlockedUser.objects.filter(
                blocker=profile_user,
                blocked=self.request.user
            ).exists()
        else:
            context['is_blocked'] = False
            context['is_blocked_by'] = False
        
        # Add context for agent-specific data (for the profile being viewed)
        if profile_user.is_agent:
            # Check if agent_profile exists before accessing to avoid duplicate queries
            if hasattr(profile_user, 'agent_profile_id') and profile_user.agent_profile_id:
                # Prefetch agent profile and related data
                agent_profile = profile_user.agent_profile
                context['agent_profile'] = agent_profile
                
                # Get total views efficiently
                context['total_views'] = profile_user.listings.aggregate(
                    total_views=Sum('view_count')
                )['total_views'] or 0
        
        # Add agencies for dropdown (only for own profile editing)
        if self.request.user == profile_user:
            from apps.agents.models import Agency
            # Cache agencies query
            context['agencies'] = Agency.objects.all()

        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Update user profile"""
    model = User
    # form_class = UserUpdateForm
    fields = ['first_name', 'last_name', 'username']
    template_name = 'apps/accounts/profile_edit.html'
    success_url = reverse_lazy('accounts:profile')
    
    def get_object(self):
        return self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Ensure profile exists
        profile, created = Profile.objects.get_or_create(user=self.request.user)
        
        if self.request.POST:
            context['profile_form'] = UserProfileUpdateForm(
                self.request.POST, 
                self.request.FILES,
                instance=profile
            )
        else:
            context['profile_form'] = UserProfileUpdateForm(
                instance=profile
            )
        return context
    
    def form_invalid(self, form):
        # Check if this is an AJAX request
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': '\n'.join([f'{k}: {v[0]}' for k, v in form.errors.items()])
            })
        else:
            return super().form_invalid(form)
    
    def form_valid(self, form):
        # Get profile form from POST data
        profile, created = Profile.objects.get_or_create(user=self.request.user)
        profile_form = UserProfileUpdateForm(
            self.request.POST,
            self.request.FILES,
            instance=profile
        )
        
        if profile_form.is_valid():
            # Save user form
            form.save()
            # Save profile form
            profile_form.save()
            
            # Check if this is an AJAX request
            if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True})
            else:
                messages.success(self.request, 'Your profile has been updated successfully!')
                return super().form_valid(form)
        else:
            # If profile form is invalid, check if AJAX
            if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': '\n'.join([f'{k}: {v[0]}' for k, v in profile_form.errors.items()])
                })
            else:
                return self.form_invalid(form)


class DashboardView(LoginRequiredMixin, TemplateView):
    """User dashboard"""
    template_name = 'apps/accounts/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get or create unified profile with select_related to avoid duplicate queries
        profile, created = Profile.objects.get_or_create(user=user)
        context['profile'] = profile
        
        # Get messaging statistics
        from apps.messaging.models import Thread, Message
        
        # Get unread messages count - optimized query
        # Count unread messages (messages not sent by user and not read)
        threads = Thread.objects.filter(
            Q(sender=user) | Q(recipient=user),
            is_active=True
        ).select_related('sender', 'recipient')
        
        unread_count = Message.objects.filter(
            thread__in=threads,
            is_read=False
        ).exclude(sender=user).count()
        
        # Get recent threads with their last message for display - optimized with prefetch_related
        recent_threads = threads.order_by('-updated_at')[:5]
        
        context.update({
            'unread_messages': unread_count,
            'sent_messages': threads.filter(sender=user).count(),
            'recent_threads': recent_threads,
        })
        
        # Get user statistics
        # Calculate total views for all user's listings
        from apps.core.models import Listing
        total_views = Listing.objects.filter(user=user).aggregate(
            total_views=Sum('view_count')
        )['total_views'] or 0
        
        context['total_views'] = total_views
        
        if user.is_agent:
            from apps.core.models import Listing
            
            # Optimize listing queries with select_related and prefetch_related
            listings_query = Listing.objects.filter(user=user).select_related('property_type').prefetch_related('images')
            
            context.update({
                'total_listings': listings_query.count(),
                'active_listings': listings_query.filter(is_active=True).count(),
                'recent_listings': listings_query.order_by('-created_at')[:5],
            })
        else:
            from apps.favorites.models import Favorite
            from apps.search.models import SavedSearch, SearchHistory
            
            # Optimize favorites and searches queries
            favorites_query = Favorite.objects.filter(user=user).select_related('listing', 'listing__property_type')
            
            # Get recent searches with deduplication
            recent_searches = SearchHistory.objects.filter(user=user).order_by('-created_at')[:10]
            
            # Get recommended properties based on user's favorites and search history
            recommended_properties = self.get_recommended_properties(user)
            
            context.update({
                'total_favorites': favorites_query.count(),
                'saved_searches': SavedSearch.objects.filter(user=user).count(),
                'recent_favorites': favorites_query.order_by('-created_at')[:3],
                'recent_searches': recent_searches,
                'recommended_properties': recommended_properties,
            })
        
        return context

    def get_recommended_properties(self, user):
        """
        Get recommended properties based on user's favorites and search history
        """
        from apps.core.models import Listing
        from apps.favorites.models import Favorite
        from django.db.models import Q
        from collections import defaultdict
        import random
        
        # Get user's favorite properties
        favorites = Favorite.objects.filter(user=user).select_related(
            'listing', 'listing__property_type', 'listing__user'
        )
        
        if not favorites:
            # No favorites, return empty list
            return []
        
        # Analyze user's preferences from favorites
        preferred_cities = defaultdict(int)
        preferred_types = defaultdict(int)
        avg_price = 0
        price_count = 0
        
        for fav in favorites:
            listing = fav.listing
            if listing.city:
                preferred_cities[listing.city] += 1
            if listing.property_type:
                preferred_types[listing.property_type.name] += 1
            if listing.sale_price:
                avg_price += listing.sale_price
                price_count += 1
        
        # Calculate average price
        if price_count > 0:
            avg_price = avg_price / price_count
        
        # Get top preferences
        top_cities = [city for city, _ in sorted(preferred_cities.items(), key=lambda x: x[1], reverse=True)[:3]]
        top_types = list(preferred_types.keys())[:2]
        
        # Build query for recommendations
        queryset = Listing.objects.filter(
            is_active=True,
            is_public=True
        ).exclude(
            # Exclude user's own listings and already favorited
            Q(user=user) | Q(id__in=favorites.values('listing_id'))
        ).select_related('property_type', 'user').prefetch_related('images')
        
        # Apply preference filters
        if top_cities:
            queryset = queryset.filter(city__in=top_cities)
        
        if top_types:
            queryset = queryset.filter(property_type__name__in=top_types)
        
        # Price range filter (within 50% of average price)
        if avg_price > 0:
            from decimal import Decimal
            min_price = avg_price * Decimal('0.5')
            max_price = avg_price * Decimal('1.5')
            queryset = queryset.filter(sale_price__gte=min_price, sale_price__lte=max_price)
        
        # Get recommended properties with some randomness
        recommended = list(queryset.order_by('-created_at')[:20])
        
        # Shuffle and return top 5
        random.shuffle(recommended)
        return recommended[:5]


class CustomPasswordResetView(PasswordResetView):
    """Custom password reset view with DEBUG mode bypass"""
    template_name = 'apps/accounts/password_reset.html'
    email_template_name = 'apps/accounts/password_reset_email.html'
    subject_template_name = 'apps/accounts/password_reset_subject.txt'
    success_url = reverse_lazy('accounts:password_reset_done')
    
    def form_valid(self, form):
        email = form.cleaned_data.get('email')
        
        # In DEBUG mode, bypass email and redirect directly to reset link
        if settings.DEBUG:
            try:
                user = User.objects.get(email__iexact=email)
                # Generate token and uid
                token = default_token_generator.make_token(user)
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                
                # Build reset URL
                reset_url = self.request.build_absolute_uri(
                    reverse('accounts:password_reset_confirm', kwargs={'uidb64': uid, 'token': token})
                )
                
                messages.info(
                    self.request,
                    f'DEBUG MODE: Reset link generated. Click here or copy this URL: {reset_url}'
                )
                # Store the URL in session for display
                self.request.session['debug_reset_url'] = reset_url
                return HttpResponseRedirect(self.success_url)
            except User.DoesNotExist:
                messages.error(self.request, 'No account found with that email address.')
                return self.form_invalid(form)
        
        # Production: send actual email
        messages.success(
            self.request, 
            'Password reset link has been sent to your email address.'
        )
        return super().form_valid(form)


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    """Custom password reset confirm view"""
    template_name = 'apps/accounts/password_reset_confirm.html'
    success_url = reverse_lazy('accounts:login')
    
    def form_valid(self, form):
        messages.success(self.request, 'Your password has been reset successfully!')
        return super().form_valid(form)


# AJAX Views
@login_required
@require_POST
def update_notification_settings(request):
    """Update user notification preferences"""
    try:
        data = json.loads(request.body)
        profile, created = Profile.objects.get_or_create(user=request.user)
        
        # Update notification settings
        if 'email_notifications' in data:
            profile.email_notifications = data.get('email_notifications', True)
        if 'push_notifications' in data:
            profile.push_notifications = data.get('push_notifications', True)
        if 'message_popup_notifications' in data:
            profile.message_popup_notifications = data.get('message_popup_notifications', True)
        
        profile.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Notification settings updated successfully'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def delete_account(request):
    """Delete user account permanently"""
    try:
        password = request.POST.get('password')
        
        if not password:
            messages.error(request, 'Password is required to delete your account.')
            return redirect('accounts:profile')
        
        if not request.user.check_password(password):
            messages.error(request, 'Incorrect password. Please try again.')
            return redirect('accounts:profile')
        
        # Soft delete by deactivating and anonymizing account
        user = request.user
        user.is_active = False
        user.email = f'deleted_{user.pk}_{user.email}'
        user.username = f'deleted_{user.pk}'
        user.first_name = ''
        user.last_name = ''
        user.save()
        
        from django.contrib.auth import logout as auth_logout
        auth_logout(request)
        
        messages.success(request, 'Your account has been permanently deleted.')
        return redirect('listings:index')
    
    except Exception as e:
        messages.error(request, f'Error deleting account: {str(e)}')
        return redirect('accounts:profile')


def login(request):
    """Legacy login view - redirect to class-based view"""
    return CustomLoginView.as_view()(request)


def logout(request):
    """Legacy logout view - redirect to class-based view"""
    return CustomLogoutView.as_view()(request)


def register(request):
    """Legacy register view - redirect to class-based view"""
    return SignUpView.as_view()(request)


@login_required
@require_POST
def change_profile_photo(request):
    """Change user profile photo"""
    from django.http import JsonResponse
    
    try:
        if 'profile_picture' not in request.FILES:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'No photo uploaded'}, status=400)
            messages.error(request, 'No photo uploaded')
            return redirect('accounts:profile')
        
        profile_picture = request.FILES['profile_picture']
        
        # Validate file size (5MB max)
        if profile_picture.size > 5 * 1024 * 1024:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'Photo size must be less than 5MB'}, status=400)
            messages.error(request, 'Photo size must be less than 5MB')
            return redirect('accounts:profile')
        
        # Validate file type
        allowed_types = ['image/jpeg', 'image/png', 'image/gif']
        if profile_picture.content_type not in allowed_types:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'Only JPG, PNG, and GIF files are allowed'}, status=400)
            messages.error(request, 'Only JPG, PNG, and GIF files are allowed')
            return redirect('accounts:profile')
        
        # Get or create the user's profile
        profile, created = Profile.objects.get_or_create(user=request.user)
        
        # Delete old photo if exists
        if profile.profile_picture:
            profile.profile_picture.delete(save=False)
        
        # Save new photo to Profile model
        profile.profile_picture = profile_picture
        profile.save()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'message': 'Profile photo updated successfully!'})
        
        messages.success(request, 'Profile photo updated successfully!')
        return redirect('accounts:profile')
        
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': f'Error uploading photo: {str(e)}'}, status=500)
        messages.error(request, f'Error uploading photo: {str(e)}')
        return redirect('accounts:profile')


@login_required
@require_POST
def remove_profile_photo(request):
    """Remove user profile photo"""
    from django.http import JsonResponse
    
    try:
        profile, created = Profile.objects.get_or_create(user=request.user)
        
        if profile.profile_picture:
            profile.profile_picture.delete(save=False)
            profile.profile_picture = None
            profile.save()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Profile photo removed successfully!'})
            
            messages.success(request, 'Profile photo removed successfully!')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'No photo to remove'}, status=400)
            messages.info(request, 'No photo to remove')
        
        return redirect('accounts:profile')
        
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': f'Error removing photo: {str(e)}'}, status=500)
        messages.error(request, f'Error removing photo: {str(e)}')
        return redirect('accounts:profile')


@login_required
@require_POST
def change_password(request):
    """Change user password"""
    try:
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        # Validate input
        if not current_password or not new_password or not confirm_password:
            messages.error(request, 'All fields are required')
            return redirect('accounts:profile')
        
        # Check current password
        if not request.user.check_password(current_password):
            messages.error(request, 'Current password is incorrect')
            return redirect('accounts:profile')
        
        # Check if new passwords match
        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match')
            return redirect('accounts:profile')
        
        # Validate password strength
        if len(new_password) < 8:
            messages.error(request, 'Password must be at least 8 characters long')
            return redirect('accounts:profile')
        
        # Change password
        user = request.user
        user.set_password(new_password)
        user.save()
        
        # Re-authenticate user to keep them logged in
        update_session_auth_hash(request, user)
        
        messages.success(request, 'Password changed successfully!')
        return redirect('accounts:profile')
        
    except Exception as e:
        messages.error(request, f'Error changing password: {str(e)}')
        return redirect('accounts:profile')


@login_required
@require_POST
def deactivate_account(request):
    """Deactivate user account temporarily"""
    try:
        user = request.user
        user.is_active = False
        user.save()
        
        from django.contrib.auth import logout as auth_logout
        auth_logout(request)
        
        messages.info(request, 'Your account has been deactivated. You can reactivate it anytime by logging in again.')
        return redirect('listings:index')
        
    except Exception as e:
        messages.error(request, f'Error deactivating account: {str(e)}')
        return redirect('accounts:profile')


# Impersonation Views (using django-hijack)
class SuperuserRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure only superusers can access the view"""
    def test_func(self):
        return self.request.user.is_superuser


class ImpersonateUserSelectView(SuperuserRequiredMixin, ListView):
    """View for superuser to select a user to impersonate"""
    model = User
    template_name = 'apps/accounts/impersonate_select.html'
    context_object_name = 'users'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = User.objects.filter(is_active=True).order_by('-date_joined')
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(
                Q(username__icontains=query) |
                Q(email__icontains=query) |
                Q(first_name__icontains=query) |
                Q(last_name__icontains=query)
            )
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '')
        return context


@login_required
@require_POST
def block_user(request, user_id):
    """Block or unblock a user"""
    try:
        from django.http import JsonResponse
        from .models import BlockedUser
        
        user_to_block = get_object_or_404(User, id=user_id)
        
        # Prevent blocking self
        if user_to_block == request.user:
            return JsonResponse({
                'success': False,
                'message': 'You cannot block yourself'
            }, status=400)
        
        # Check if already blocked
        blocked_user = BlockedUser.objects.filter(
            blocker=request.user,
            blocked=user_to_block
        ).first()
        
        if blocked_user:
            # Unblock the user
            blocked_user.delete()
            return JsonResponse({
                'success': True,
                'message': 'User unblocked successfully',
                'is_blocked': False
            })
        else:
            # Block the user
            BlockedUser.objects.create(
                blocker=request.user,
                blocked=user_to_block
            )
            return JsonResponse({
                'success': True,
                'message': 'User blocked successfully',
                'is_blocked': True
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)


@login_required
def check_block_status(request, user_id):
    """Check if a user is blocked or has blocked the current user"""
    try:
        from django.http import JsonResponse
        from .models import BlockedUser
        
        user_to_check = get_object_or_404(User, id=user_id)
        
        # Check block status
        is_blocked = BlockedUser.objects.filter(
            blocker=request.user,
            blocked=user_to_check
        ).exists()
        is_blocked_by = BlockedUser.objects.filter(
            blocker=user_to_check,
            blocked=request.user
        ).exists()
        
        return JsonResponse({
            'is_blocked': is_blocked,
            'is_blocked_by': is_blocked_by
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)



# API Views for Mobile App
@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def api_login(request):
    """API endpoint for user login"""
    serializer = LoginSerializer(data=request.data, context={'request': request})
    
    if serializer.is_valid():
        user = serializer.validated_data['user']
        
        # Get or create token for the user
        token, created = Token.objects.get_or_create(user=user)
        
        # Get user profile data
        profile_serializer = UserProfileSerializer(user)
        
        # Get user stats
        from apps.core.models import Listing
        from apps.favorites.models import Favorite
        
        properties_count = Listing.objects.filter(user=user).count()
        favorites_count = Favorite.objects.filter(user=user).count()
        
        stats_serializer = UserStatsSerializer({
            'properties_count': properties_count,
            'favorites_count': favorites_count,
            'is_agent': user.is_agent
        })
        
        return Response({
            'success': True,
            'token': token.key,
            'user': profile_serializer.data,
            'stats': stats_serializer.data
        }, status=status.HTTP_200_OK)
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def api_logout(request):
    """API endpoint for user logout"""
    try:
        # Delete the user's token
        request.user.auth_token.delete()
        
        return Response({
            'success': True,
            'message': 'Logged out successfully'
        }, status=status.HTTP_200_OK)
    except:
        return Response({
            'success': False,
            'message': 'Error logging out'
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def api_profile(request):
    """API endpoint to get user profile"""
    serializer = UserProfileSerializer(request.user)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def api_user_stats(request):
    """API endpoint to get user statistics"""
    from apps.core.models import Listing
    from apps.favorites.models import Favorite
    
    properties_count = Listing.objects.filter(user=request.user).count()
    favorites_count = Favorite.objects.filter(user=request.user).count()
    
    serializer = UserStatsSerializer({
        'properties_count': properties_count,
        'favorites_count': favorites_count,
        'is_agent': request.user.is_agent
    })
    
    return Response(serializer.data)
