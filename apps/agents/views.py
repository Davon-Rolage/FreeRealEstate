from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Avg, Count
from django.http import JsonResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
import json

from .models import Agency, AgentProfile
from apps.core.models import Listing
from apps.messaging.models import Thread, Message
from django.utils.translation import gettext_lazy as _
from apps.notifications.tasks import (
    notify_agent_of_inquiry_task,
    notify_user_inquiry_receipt_task,
)
from utils.mixins import AgentRequiredMixin
# from utils.mixins import VerifiedAgentRequiredMixin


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
        
        # Experience filter removed
        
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
        
        # Get agent's listings
        if can_see_hidden:
            context['listings'] = Listing.objects.filter(
                user=agent.user,
                is_active=True
            ).select_related('property_type').prefetch_related('images')[:6]
            total_listings = Listing.objects.filter(user=agent.user, is_active=True).count()
        else:
            context['listings'] = Listing.objects.filter(
                user=agent.user,
                is_active=True,
                is_public=True
            ).select_related('property_type').prefetch_related('images')[:6]
            total_listings = Listing.objects.filter(user=agent.user, is_active=True, is_public=True).count()

        context.update({
            'total_listings': total_listings,
        })
        
        return context


class AgentCreateView(LoginRequiredMixin, CreateView):
    """Create agent profile"""
    model = AgentProfile
    template_name = 'apps/agents/create.html'
    fields = [
        'agency', 'license_number', 'bio',
        'phone', 'specialties', 'languages'
    ]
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
        context['agencies'] = Agency.objects.filter(is_active=True)
        return context
    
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
            from apps.core.models import Listing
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
