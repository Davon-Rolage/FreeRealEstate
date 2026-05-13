from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from django.views.generic import ListView, DetailView, CreateView
from functools import wraps

from django.core.cache import cache
from apps.listings.models import Listing
from apps.notifications.tasks import (
    notify_agent_of_inquiry_task,
    notify_user_inquiry_receipt_task,
)
from .forms import AgentProfileForm
from .models import Agency, AgentProfile
from apps.favorites.models import Favorite
from utils.cache_utils import (
    agent_list_cache_key,
    agent_detail_cache_key,
    agent_stats_cache_key,
    property_types_cache_key,
    CACHE_TTL_SHORT,
    CACHE_TTL_MEDIUM,
    CACHE_TTL_LONG,
)


# from utils.mixins import VerifiedAgentRequiredMixin


def token_required(f):
    """Decorator to require token authentication for API views"""
    @wraps(f)
    def wrap(request, *args, **kwargs):
        # Get token from Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if auth_header and auth_header.startswith('Token '):
            token = auth_header[6:]  # Remove 'Token ' prefix
            from django.contrib.auth import get_user_model
            User = get_user_model()
            try:
                from rest_framework.authtoken.models import Token
                token_obj = Token.objects.get(key=token)
                request.user = token_obj.user
                return f(request, *args, **kwargs)
            except Token.DoesNotExist:
                return JsonResponse({'error': 'Invalid token'}, status=401)
        else:
            return JsonResponse({'error': 'Authentication required'}, status=401)
    return wrap


class AgentListView(ListView):
    """List all agents with filtering and search"""
    model = AgentProfile
    template_name = 'apps/agents/list.html'
    context_object_name = 'agents'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = AgentProfile.objects.filter(
            user__is_active=True,
            user__is_superuser=False,
            is_verified=True
        ).select_related('user', 'agency', 'user__profile')
        
        # Annotate stats for all agents
        queryset = queryset.annotate(
            listings_count=Count('user__listings', filter=Q(user__listings__is_active=True)),
            sold_properties=Count('user__listings', filter=Q(user__listings__is_active=True) & Q(user__listings__availability__name='Sold')),
        )
        
        # Search functionality
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(user__first_name__icontains=search_query) |
                Q(user__last_name__icontains=search_query) |
                Q(user__email__icontains=search_query) |
                Q(bio__icontains=search_query) |
                Q(service_areas__icontains=search_query) |
                Q(agency__name__icontains=search_query)
            )
        
        # Specialties filter
        specialties = self.request.GET.get('specialties')
        if specialties:
            queryset = queryset.filter(specialties__icontains=specialties)
        
        # Location filter
        location = self.request.GET.get('location')
        if location:
            queryset = queryset.filter(service_areas__icontains=location)
        
        # Verified only filter
        verified_only = self.request.GET.get('verified_only')
        if verified_only:
            queryset = queryset.filter(is_verified=True)
        
        # Sorting
        sort = self.request.GET.get('sort', 'name')
        if sort == 'name':
            queryset = queryset.order_by('user__first_name', 'user__last_name')
        elif sort == '-listings_count':
            queryset = queryset.order_by('-listings_count')
        else:
            queryset = queryset.order_by(sort)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Use paginator's count to avoid duplicate query
        context['total_count'] = context['paginator'].count if context.get('paginator') else 0
        return context


class AgentDetailView(DetailView):
    """Detail view for a single agent"""
    model = AgentProfile
    template_name = 'apps/agents/detail.html'
    context_object_name = 'agent'
    slug_url_kwarg = 'username'  # Tell DetailView to use 'username' from URL
    slug_field = 'user__username'  # Use user's username field for lookup
    
    def get_queryset(self):
        return AgentProfile.objects.filter(
            user__is_active=True
        ).select_related('user', 'agency').prefetch_related('verification_request')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        agent = self.get_object()
        
        # Determine if user can see non-public listings (owner or superuser)
        can_see_hidden = self.request.user.is_superuser or self.request.user == agent.user
        cache_suffix = 'all' if can_see_hidden else 'public'
        cache_key = agent_stats_cache_key(f"{agent.id}:{cache_suffix}")
        
        # Try to get cached agent stats
        cached = cache.get(cache_key)
        if cached is not None:
            context.update(cached)
            return context
        
        # Get agent's listings
        if can_see_hidden:
            listings = list(Listing.objects.filter(
                user=agent.user,
                is_active=True
            ).select_related('property_type').prefetch_related('images')[:6])
            total_listings = Listing.objects.filter(user=agent.user, is_active=True).count()
        else:
            listings = list(Listing.objects.filter(
                user=agent.user,
                is_active=True,
                is_public=True
            ).select_related('property_type').prefetch_related('images')[:6])
            total_listings = Listing.objects.filter(user=agent.user, is_active=True, is_public=True).count()

        cached = {
            'listings': listings,
            'total_listings': total_listings,
        }
        cache.set(cache_key, cached, CACHE_TTL_MEDIUM)
        context.update(cached)
        
        return context


class AgentCreateView(LoginRequiredMixin, CreateView):
    """Create agent profile"""
    model = AgentProfile
    template_name = 'apps/agents/create.html'
    form_class = AgentProfileForm
    success_url = reverse_lazy('accounts:dashboard')
    
    def dispatch(self, request, *args, **kwargs):
        # Check if user already has an agent profile
        if hasattr(request.user, 'agent_profile'):
            # If already verified, go to profile
            if request.user.agent_profile.is_verified:
                messages.info(request, _("Your agent profile is already created and verified."))
                return redirect('agents:detail', username=request.user.username)
            # If not verified, redirect to verification submission
            else:
                messages.info(request, _("You already have an agent profile. Please submit your verification request."))
                return redirect('agents:submit_verification')
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['agency_list'] = list(
            Agency.objects.filter(is_active=True).values_list('name', flat=True)
        )
        return context
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['for_verification'] = False
        return kwargs
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        # Set user as agent
        self.request.user.is_agent = True
        self.request.user.save()
        
        messages.success(
            self.request, 
            'Agent profile created! Your profile will be reviewed and verified soon.'
        )
        return super().form_valid(form)


class AgencyListView(ListView):
    """List all agencies"""
    model = Agency
    template_name = 'apps/agents/list.html'
    context_object_name = 'agencies'
    paginate_by = 12
    
    def get_queryset(self):
        return Agency.objects.annotate(
            agent_count=Count('agentprofile', filter=Q(agentprofile__user__is_active=True))
        ).order_by('name')


class AgencyDetailView(DetailView):
    """Detail view for an agency"""
    model = Agency
    template_name = 'apps/agents/agency_detail.html'
    context_object_name = 'agency'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        agency = self.get_object()
        
        # Get agency agents
        context['agents'] = AgentProfile.objects.filter(
            agency=agency,
            user__is_active=True,
            is_verified=True
        ).select_related('user').annotate(
            listings_count=Count('user__listing', filter=Q(user__listing__is_active=True))
        )
        
        return context


# AJAX Views
@login_required
@require_POST
def contact_agent(request, agent_id):
    """Send message to agent"""
    try:
        agent = get_object_or_404(AgentProfile, id=agent_id, user__is_active=True)
        message = request.POST.get('message')
        listing_id = request.POST.get('listing_id')
        
        if not message:
            return JsonResponse({
                'success': False,
                'message': 'Message cannot be empty'
            }, status=400)
        
        # Create message thread
        from apps.messaging.models import Thread, Message
        thread, created = Thread.objects.get_or_create(
            sender=request.user,
            recipient=agent.user,
            defaults={'subject': 'Property Inquiry'}
        )
        
        # Add message
        Message.objects.create(
            thread=thread,
            sender=request.user,
            content=message
        )
        
        # Link to listing if provided
        listing = None
        if listing_id:
            from apps.listings.models import Listing
            listing = get_object_or_404(Listing, id=listing_id)
            thread.listing = listing
            thread.save()

        notify_agent_of_inquiry_task.delay(
            agent_user_id=agent.user_id,
            sender_user_id=request.user.id,
            message=message,
            thread_id=thread.id,
            listing_id=listing.id if listing else None,
        )

        notify_user_inquiry_receipt_task.delay(
            user_id=request.user.id,
            agent_user_id=agent.user_id,
            message=message,
            thread_id=thread.id,
            listing_id=listing.id if listing else None,
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Message sent successfully!',
            'thread_id': thread.id
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def rate_agent(request, agent_id):
    """Rate an agent"""
    try:
        agent = get_object_or_404(AgentProfile, id=agent_id, user__is_active=True)
        rating = int(request.POST.get('rating'))
        comment = request.POST.get('comment', '')
        transaction_type = request.POST.get('transaction_type', 'inquiry')
        
        if rating < 1 or rating > 5:
            return JsonResponse({
                'success': False,
                'message': 'Rating must be between 1 and 5'
            }, status=400)
        
        # Reviews functionality has been removed
        return JsonResponse({
            'success': False,
            'message': 'Reviews functionality has been disabled'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


def index(request):
    """Legacy index view - redirect to agent list"""
    return AgentListView.as_view()(request)


def _build_agent_data(agent, request):
    """Helper function to build agent data dictionary for API responses"""
    profile_photo_url = None
    if hasattr(agent.user, 'profile') and hasattr(agent.user.profile, 'profile_picture') and agent.user.profile.profile_picture:
        profile_photo_url = request.build_absolute_uri(agent.user.profile.profile_picture.url)
    
    agency_logo_url = None
    if agent.agency and agent.agency.logo:
        agency_logo_url = request.build_absolute_uri(agent.agency.logo.url)
    
    return {
        'id': agent.id,
        'user_id': agent.user.id,
        'username': agent.user.username,
        'first_name': agent.user.first_name or '',
        'last_name': agent.user.last_name or '',
        'email': agent.user.email,
        'bio': agent.bio or '',
        'phone': agent.phone or '',
        'license_number': agent.license_number or '',
        'specialties': agent.specialties or '',
        'languages': agent.languages or '',
        'service_areas': agent.service_areas or [],
        'is_verified': agent.is_verified,
        'profile_photo': profile_photo_url,
        'agency': {
            'id': agent.agency.id,
            'name': agent.agency.name,
            'logo': agency_logo_url,
        } if agent.agency else None,
        'listings_count': agent.get_visible_listings_count(),
        'properties_sold': agent.properties_sold(),
        'created_at': agent.created_at.isoformat(),
    }


def api_agents(request):
    """API endpoint for agents list (mobile app)"""
    if request.method == 'GET':
        # Filter verified agents with active accounts
        agents = AgentProfile.objects.filter(
            user__is_active=True,
            user__is_superuser=False,
            is_verified=True
        ).select_related('user', 'user__profile', 'agency').order_by('user__first_name', 'user__last_name')
        
        agents_list = []
        for agent in agents:
            agents_list.append(_build_agent_data(agent, request))
        
        return JsonResponse({'results': agents_list})
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


def api_agent_detail(request, agent_id):
    """API endpoint for single agent details (mobile app)"""
    if request.method == 'GET':
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            
            # First try to get AgentProfile
            try:
                agent = get_object_or_404(
                    AgentProfile.objects.select_related('user', 'user__profile', 'agency'),
                    id=agent_id,
                    user__is_active=True
                )
                return JsonResponse(_build_agent_data(agent, request))
            except:
                # If no AgentProfile, check if it's a superuser
                user = get_object_or_404(
                    User.objects.select_related('profile'),
                    id=agent_id,
                    is_active=True
                )
                
                # Return basic user data for superusers without AgentProfile
                profile_photo_url = None
                if hasattr(user, 'profile') and hasattr(user.profile, 'profile_picture') and user.profile.profile_picture:
                    profile_photo_url = request.build_absolute_uri(user.profile.profile_picture.url)
                
                return JsonResponse({
                    'id': user.id,
                    'user_id': user.id,
                    'username': user.username,
                    'first_name': user.first_name or '',
                    'last_name': user.last_name or '',
                    'email': user.email,
                    'bio': user.profile.bio if hasattr(user, 'profile') and user.profile else '',
                    'phone': user.profile.phone if hasattr(user, 'profile') and user.profile else '',
                    'license_number': '',
                    'specialties': '',
                    'languages': '',
                    'service_areas': [],
                    'is_verified': True,  # Superusers are considered verified
                    'profile_photo': profile_photo_url,
                    'agency': None,
                    'listings_count': 0,
                    'properties_sold': 0,
                    'created_at': user.date_joined.isoformat(),
                })
        
        except Exception as e:
            print("************\n\n", e, "\n\n************")
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@token_required
def api_agent_dashboard(request):
    """API endpoint for agent dashboard statistics"""
    if request.method == 'GET':
        # Check if user is an agent or superuser
        try:
            agent_profile = AgentProfile.objects.get(user=request.user)
        except AgentProfile.DoesNotExist:
            if not request.user.is_superuser:
                return JsonResponse({'error': 'Agent profile not found'}, status=403)
            agent_profile = None
        
        # Calculate stats
        user_listings = Listing.objects.filter(user=request.user)
        
        # Total listings
        total_listings = user_listings.count()
        
        # Active listings
        active_listings = user_listings.filter(is_active=True, is_public=True).count()
        
        # Sold properties
        sold_properties = user_listings.filter(availability__code='sold').count()
        
        # Pending inquiries (mock data for now - would need inquiry model)
        pending_inquiries = 0
        
        # Recent views (mock data - would need view tracking model)
        recent_views = 0
        
        # Favorite count
        favorite_count = Favorite.objects.filter(listing__user=request.user).count()
        
        stats = {
            'totalListings': total_listings,
            'activeListings': active_listings,
            'soldProperties': sold_properties,
            'pendingInquiries': pending_inquiries,
            'recentViews': recent_views,
            'favoriteCount': favorite_count,
        }
        
        # Recent activity (mock data for now)
        recent_activity = []
        
        return JsonResponse({
            'stats': stats,
            'recent_activity': recent_activity,
        })
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)
