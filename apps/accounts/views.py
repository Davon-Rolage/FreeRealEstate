import json
import logging
import requests

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Sum, Q
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.decorators.http import require_POST
from django.views.generic import UpdateView, DetailView, TemplateView, ListView
from rest_framework import status, permissions
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount

from allauth.socialaccount.models import SocialAccount, SocialApp
from allauth.account.models import EmailAddress

from .forms import UserProfileUpdateForm
from .models import User, Profile
from .serializers import LoginSerializer, UserProfileSerializer, UserStatsSerializer, RegisterSerializer
from utils.validators import validate_image_upload

from apps.agents.forms import AgentProfileForm
from apps.agents.models import Agency

logger = logging.getLogger(__name__)


class ProfileView(LoginRequiredMixin, DetailView):
    """View and update user profile"""
    model = User
    template_name = 'apps/accounts/profile.html'
    context_object_name = 'profile_user'
    slug_url_kwarg = 'username'
    slug_field = 'username'

    def post(self, request, *args, **kwargs):
        """Handle profile update POST requests"""
        if self.get_object() != request.user:
            messages.error(request, "You can only edit your own profile")
            return redirect('accounts:profile')

        try:
            user = request.user

            if 'username' in request.POST:
                new_username = request.POST.get('username', '').strip()
                if new_username and new_username != user.username:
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

            profile, created = Profile.objects.get_or_create(user=user)

            if 'bio' in request.POST:
                profile.bio = request.POST.get('bio', '').strip()
            if 'location' in request.POST:
                profile.location = request.POST.get('location', '').strip()
            if 'website' in request.POST:
                profile.website = request.POST.get('website', '').strip()

            if 'message_popup_notifications' in request.POST:
                profile.message_popup_notifications = request.POST.get('message_popup_notifications') == 'true'
            if 'email_notifications' in request.POST:
                profile.email_notifications = request.POST.get('email_notifications') == 'true'
            if 'preferred_language' in request.POST:
                profile.preferred_language = request.POST.get('preferred_language', 'en')

            profile.save()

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

                if 'agency' in request.POST:
                    agency_id = request.POST.get('agency')
                    if agency_id:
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

        return HttpResponseRedirect(reverse('accounts:profile'))

    def get_object(self):
        if not hasattr(self, '_cached_object'):
            if 'username' in self.kwargs:
                self._cached_object = get_object_or_404(User, username=self.kwargs['username'])
            else:
                self._cached_object = self.request.user
        return self._cached_object

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile_user = self.get_object()
        profile, created = Profile.objects.get_or_create(user=profile_user)
        context['profile'] = profile
        context['is_own_profile'] = self.request.user == profile_user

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

        if profile_user.is_agent:
            if hasattr(profile_user, 'agent_profile_id') and profile_user.agent_profile_id:
                agent_profile = profile_user.agent_profile
                context['agent_profile'] = agent_profile
                context['total_views'] = profile_user.listings.aggregate(
                    total_views=Sum('view_count')
                )['total_views'] or 0

        if self.request.user == profile_user:
            context['agencies'] = Agency.objects.all()

        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Update user profile"""
    model = User
    fields = ['first_name', 'last_name', 'username', 'email']
    template_name = 'apps/accounts/profile_edit.html'
    success_url = reverse_lazy('accounts:profile')

    def get_object(self):
        return self.request.user

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for field_name in ['first_name', 'last_name', 'username', 'email']:
            if field_name in form.fields:
                form.fields[field_name].widget.attrs['class'] = 'form-control'
        return form

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile, created = Profile.objects.get_or_create(user=self.request.user)

        if self.request.POST:
            context['profile_form'] = UserProfileUpdateForm(
                self.request.POST,
                self.request.FILES,
                instance=profile
            )
        else:
            context['profile_form'] = UserProfileUpdateForm(instance=profile)

        # Add agent form for agents
        if self.request.user.is_agent:
            agent_profile = getattr(self.request.user, 'agent_profile', None)
            if self.request.POST and agent_profile:
                context['agent_form'] = AgentProfileForm(
                    self.request.POST,
                    instance=agent_profile,
                    for_verification=False
                )
            elif agent_profile:
                context['agent_form'] = AgentProfileForm(instance=agent_profile, for_verification=False)
            else:
                context['agent_form'] = None
            context['agency_list'] = list(
                Agency.objects.filter(is_active=True).values_list('name', flat=True)
            )

        return context

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': '\n'.join([f'{k}: {v[0]}' for k, v in form.errors.items()])
            })
        return super().form_invalid(form)

    def form_valid(self, form):
        profile, created = Profile.objects.get_or_create(user=self.request.user)
        profile_form = UserProfileUpdateForm(
            self.request.POST,
            self.request.FILES,
            instance=profile
        )

        forms_valid = [profile_form.is_valid()]
        agent_form = None

        if self.request.user.is_agent:
            agent_profile = getattr(self.request.user, 'agent_profile', None)
            if agent_profile:
                agent_form = AgentProfileForm(
                    self.request.POST,
                    instance=agent_profile,
                    for_verification=False
                )
                forms_valid.append(agent_form.is_valid())

        if all(forms_valid):
            form.save()
            profile_form.save()
            if agent_form:
                agent_form.save()

            if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True})
            messages.success(self.request, 'Your profile has been updated successfully!')
            return super().form_valid(form)
        else:
            if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                errors = {}
                for f in [profile_form, agent_form]:
                    if f and hasattr(f, 'errors'):
                        errors.update(f.errors)
                return JsonResponse({
                    'success': False,
                    'message': '\n'.join([f'{k}: {v[0]}' for k, v in errors.items()])
                })
            return self.form_invalid(form)


class DashboardView(LoginRequiredMixin, TemplateView):
    """User dashboard"""
    template_name = 'apps/accounts/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        profile, created = Profile.objects.get_or_create(user=user)
        context['profile'] = profile

        from apps.messaging.models import Thread, Message
        threads = Thread.objects.filter(
            Q(sender=user) | Q(recipient=user),
            is_active=True
        ).select_related('sender', 'recipient')

        unread_count = Message.objects.filter(
            thread__in=threads,
            is_read=False
        ).exclude(sender=user).count()

        recent_threads = threads.order_by('-updated_at')[:5]

        context.update({
            'unread_messages': unread_count,
            'sent_messages': threads.filter(sender=user).count(),
            'recent_threads': recent_threads,
        })

        from apps.listings.models import Listing
        total_views = Listing.objects.filter(user=user).aggregate(
            total_views=Sum('view_count')
        )['total_views'] or 0
        context['total_views'] = total_views

        if user.is_agent:
            listings_query = Listing.objects.filter(user=user).select_related('property_type').prefetch_related('images')
            context.update({
                'total_listings': listings_query.count(),
                'active_listings': listings_query.filter(is_active=True).count(),
                'recent_listings': listings_query.order_by('-created_at')[:5],
            })
        else:
            from apps.favorites.models import Favorite
            from apps.search.models import SavedSearch, SearchHistory

            favorites_query = Favorite.objects.filter(user=user).select_related('listing', 'listing__property_type')
            recent_searches = SearchHistory.objects.filter(user=user).order_by('-created_at')[:10]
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
        from apps.listings.models import Listing
        from apps.favorites.models import Favorite
        from django.db.models import Q
        from collections import defaultdict
        import random

        favorites = Favorite.objects.filter(user=user).select_related(
            'listing', 'listing__property_type', 'listing__user'
        )

        if not favorites:
            return []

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

        if price_count > 0:
            avg_price = avg_price / price_count

        top_cities = [city for city, _ in sorted(preferred_cities.items(), key=lambda x: x[1], reverse=True)[:3]]
        top_types = list(preferred_types.keys())[:2]

        queryset = Listing.objects.filter(
            is_active=True,
            is_public=True
        ).exclude(
            Q(user=user) | Q(id__in=favorites.values('listing_id'))
        ).select_related('property_type', 'user').prefetch_related('images')

        if top_cities:
            queryset = queryset.filter(city__in=top_cities)
        if top_types:
            queryset = queryset.filter(property_type__name__in=top_types)

        if avg_price > 0:
            from decimal import Decimal
            min_price = avg_price * Decimal('0.5')
            max_price = avg_price * Decimal('1.5')
            queryset = queryset.filter(sale_price__gte=min_price, sale_price__lte=max_price)

        recommended = list(queryset.order_by('-created_at')[:20])
        random.shuffle(recommended)
        return recommended[:5]


# AJAX Views
@login_required
@require_POST
def update_notification_settings(request):
    """Update user notification preferences"""
    try:
        data = json.loads(request.body)
        profile, created = Profile.objects.get_or_create(user=request.user)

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

        user = request.user

        # Delete allauth email addresses so the email can be reused
        EmailAddress.objects.filter(user=user).delete()
        # Delete social accounts
        SocialAccount.objects.filter(user=user).delete()
        # Delete auth tokens
        Token.objects.filter(user=user).delete()

        user.is_active = False
        user.email = f'deleted_{user.pk}_{user.email}'
        user.username = f'deleted_{user.pk}'
        user.first_name = ''
        user.last_name = ''
        user.phone_number = ''
        user.is_verified = False
        user.is_agent = False
        user.save()

        auth_logout(request)

        messages.success(request, 'Your account has been permanently deleted.')
        return redirect('listings:index')

    except Exception as e:
        messages.error(request, f'Error deleting account: {str(e)}')
        return redirect('accounts:profile')


@login_required
@require_POST
def change_profile_photo(request):
    """Change user profile photo"""
    try:
        if 'profile_picture' not in request.FILES:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'No photo uploaded'}, status=400)
            messages.error(request, 'No photo uploaded')
            return redirect('accounts:profile')

        profile_picture = request.FILES['profile_picture']

        try:
            validate_image_upload(profile_picture)
        except Exception as e:
            error_msg = str(e)
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': error_msg}, status=400)
            messages.error(request, error_msg)
            return redirect('accounts:profile')

        profile, created = Profile.objects.get_or_create(user=request.user)

        if profile.profile_picture:
            profile.profile_picture.delete(save=False)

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
def deactivate_account(request):
    """Deactivate user account temporarily"""
    try:
        user = request.user
        user.is_active = False
        user.save()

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

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return super().handle_no_permission()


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
        from .models import BlockedUser

        user_to_block = get_object_or_404(User, id=user_id)

        if user_to_block == request.user:
            return JsonResponse({
                'success': False,
                'message': 'You cannot block yourself'
            }, status=400)

        blocked_user = BlockedUser.objects.filter(
            blocker=request.user,
            blocked=user_to_block
        ).first()

        if blocked_user:
            blocked_user.delete()
            return JsonResponse({
                'success': True,
                'message': 'User unblocked successfully',
                'is_blocked': False
            })
        else:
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
        from .models import BlockedUser

        user_to_check = get_object_or_404(User, id=user_id)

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

        token, created = Token.objects.get_or_create(user=user)
        profile_serializer = UserProfileSerializer(user)

        from apps.listings.models import Listing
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
    from apps.listings.models import Listing
    from apps.favorites.models import Favorite

    properties_count = Listing.objects.filter(user=request.user).count()
    favorites_count = Favorite.objects.filter(user=request.user).count()

    serializer = UserStatsSerializer({
        'properties_count': properties_count,
        'favorites_count': favorites_count,
        'is_agent': request.user.is_agent
    })

    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def api_google_login(request):
    """API endpoint for Google OAuth mobile login.

    Receives a Google access_token from the mobile app, verifies it
    with Google's API, and returns a DRF auth token plus user data.
    """
    access_token = request.data.get('access_token')
    if not access_token:
        return Response({
            'success': False,
            'errors': {'access_token': ['This field is required.']}
        }, status=status.HTTP_400_BAD_REQUEST)

    google_response = requests.get(
        'https://www.googleapis.com/oauth2/v1/userinfo',
        params={'access_token': access_token},
        timeout=10,
    )

    if google_response.status_code != 200:
        return Response({
            'success': False,
            'errors': {'detail': 'Invalid or expired Google access token.'}
        }, status=status.HTTP_400_BAD_REQUEST)

    google_data = google_response.json()
    email = google_data.get('email')
    google_uid = google_data.get('id')

    if not email or not google_uid:
        return Response({
            'success': False,
            'errors': {'detail': 'Google did not provide required user information.'}
        }, status=status.HTTP_400_BAD_REQUEST)

    social_account = SocialAccount.objects.filter(provider='google', uid=google_uid).first()
    if social_account:
        user = social_account.user
    else:
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            base_username = email.split('@')[0]
            username = base_username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{counter}"
                counter += 1

            user = User.objects.create(
                username=username,
                email=email,
                first_name=google_data.get('given_name', ''),
                last_name=google_data.get('family_name', ''),
                is_active=True,
            )
            user.set_unusable_password()
            user.save()
            Profile.objects.get_or_create(user=user)

        social_account = SocialAccount.objects.create(
            user=user,
            provider='google',
            uid=google_uid,
            extra_data=google_data
        )

        try:
            app = SocialApp.objects.get(provider='google')
            social_account.socialapp_set.add(app)
        except SocialApp.DoesNotExist:
            pass

        EmailAddress.objects.get_or_create(
            user=user,
            email=email,
            defaults={'primary': True, 'verified': True}
        )

    token, created = Token.objects.get_or_create(user=user)
    profile_serializer = UserProfileSerializer(user)

    from apps.listings.models import Listing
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
    })


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def api_register(request):
    """API endpoint for user registration (mobile app).

    Creates an inactive user (matching allauth adapter behavior) and sends
    an email confirmation link. The user must verify their email before
    they can log in.
    """
    serializer = RegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data
    email = data['email']
    password = data['password1']
    first_name = data.get('first_name', '')
    last_name = data.get('last_name', '')

    # Derive username from email (matches CustomAllauthSignupForm behavior)
    base_username = email.split('@')[0]
    username = base_username
    counter = 1
    while User.objects.filter(username=username).exists():
        username = f"{base_username}{counter}"
        counter += 1

    user = User.objects.create(
        username=username,
        email=email,
        first_name=first_name,
        last_name=last_name,
        is_active=False,
        is_agent=False,
    )
    user.set_password(password)
    user.save()

    Profile.objects.get_or_create(user=user)

    email_address, _ = EmailAddress.objects.get_or_create(
        user=user,
        email=email,
        defaults={'primary': True, 'verified': False}
    )

    # Send confirmation email via allauth
    from allauth.account.internal.flows.email_verification import send_verification_email_for_user
    send_verification_email_for_user(request, user)

    return Response({
        'success': True,
        'message': 'Account created successfully. Please check your email to verify your account before logging in.'
    }, status=status.HTTP_201_CREATED)
