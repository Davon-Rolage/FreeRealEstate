from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Count, Avg, Case, When, BooleanField
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta
import json

from .models import SavedSearch, SearchHistory
from apps.core.models import Listing, PropertyType, Availability, PropertyFeature
from utils.helpers import get_client_ip


class SearchView(ListView):
    """Advanced property search view"""
    model = Listing
    template_name = 'apps/search/search.html'
    context_object_name = 'listings'
    paginate_by = 12
    
    def get_queryset(self):
        # Base queryset - only public listings for regular users, all for superusers
        if self.request.user.is_superuser:
            queryset = Listing.objects.filter(is_active=True)
        else:
            queryset = Listing.objects.filter(is_active=True, is_public=True)
        
        # User/Agent filter - for showing listings by specific agent
        username = self.request.GET.get('user')
        if username:
            queryset = queryset.filter(user__username=username)
        
        # Combined search - handle both 'search' (from index page) and 'keywords' (from search page)
        search_term = self.request.GET.get('search') or self.request.GET.get('keywords')
        if search_term:
            queryset = queryset.filter(
                Q(title__icontains=search_term) |
                Q(description__icontains=search_term) |
                Q(address__icontains=search_term) |
                Q(city__icontains=search_term) |
                Q(state__icontains=search_term) |
                Q(postal_code__icontains=search_term)
            )
        
        # Legacy location search (for backward compatibility)
        location = self.request.GET.get('location')
        if location and not search_term:  # Only use if no combined search term
            queryset = queryset.filter(
                Q(address__icontains=location) |
                Q(city__icontains=location) |
                Q(state__icontains=location) |
                Q(postal_code__icontains=location)
            )
        
        # Property type
        property_types = self.request.GET.getlist('property_type')
        if property_types:
            # Handle both numeric IDs and string names
            type_ids = []
            type_names = []
            
            for prop_type in property_types:
                if prop_type and prop_type.strip():  # Skip empty values
                    try:
                        type_ids.append(int(prop_type))
                    except ValueError:
                        type_names.append(prop_type.strip())
            
            if type_ids and type_names:
                # Mix of IDs and names - OR logic
                queryset = queryset.filter(
                    Q(property_type_id__in=type_ids) | 
                    Q(property_type__name__in=type_names)
                )
            elif type_ids:
                # Only IDs - OR logic (in= already does OR)
                queryset = queryset.filter(property_type_id__in=type_ids)
            elif type_names:
                # Only names - OR logic (in= already does OR)
                queryset = queryset.filter(property_type__name__in=type_names)
        
        # Availability
        availabilities = self.request.GET.getlist('availability')
        if availabilities:
            # Handle both numeric IDs and string names
            availability_ids = []
            availability_names = []
            
            for availability in availabilities:
                if availability and availability.strip():  # Skip empty values
                    try:
                        availability_ids.append(int(availability))
                    except ValueError:
                        availability_names.append(availability.strip())
            
            if availability_ids and availability_names:
                # Mix of IDs and names - OR logic
                queryset = queryset.filter(
                    Q(availability_id__in=availability_ids) | 
                    Q(availability__name__in=availability_names)
                )
            elif availability_ids:
                # Only IDs - OR logic (in= already does OR)
                queryset = queryset.filter(availability_id__in=availability_ids)
            elif availability_names:
                # Only names - OR logic (in= already does OR)
                queryset = queryset.filter(availability__name__in=availability_names)
        
        # Price ranges - separate for sale and rent
        min_sale_price = self.request.GET.get('min_sale_price')
        max_sale_price = self.request.GET.get('max_sale_price')
        min_rent_price = self.request.GET.get('min_rent_price')
        max_rent_price = self.request.GET.get('max_rent_price')
        
        # Legacy price range (for backward compatibility)
        min_price = self.request.GET.get('min_price')
        max_price = self.request.GET.get('max_price')
        
        # Apply sale price filters
        if min_sale_price:
            queryset = queryset.filter(sale_price__gte=min_sale_price)
        if max_sale_price:
            queryset = queryset.filter(sale_price__lte=max_sale_price)
            
        # Apply rent price filters
        if min_rent_price:
            queryset = queryset.filter(rental_price__gte=min_rent_price)
        if max_rent_price:
            queryset = queryset.filter(rental_price__lte=max_rent_price)
            
        # Legacy price range (applies to both if new ranges not used)
        if min_price and not min_sale_price and not min_rent_price:
            queryset = queryset.filter(
                Q(sale_price__gte=min_price) | Q(rental_price__gte=min_price)
            )
        if max_price and not max_sale_price and not max_rent_price:
            queryset = queryset.filter(
                Q(sale_price__lte=max_price) | Q(rental_price__lte=max_price)
            )
        
        # Property details
        bedrooms = self.request.GET.get('bedrooms')
        bathrooms = self.request.GET.get('bathrooms')
        square_meters = self.request.GET.get('square_meters')
        year_built = self.request.GET.get('year_built')
        parking_spaces = self.request.GET.get('parking_spaces')
        minimum_lease_months = self.request.GET.get('minimum_lease_months')
        
        if bedrooms:
            queryset = queryset.filter(bedrooms__gte=bedrooms)
        if bathrooms:
            queryset = queryset.filter(bathrooms__gte=bathrooms)
        if square_meters:
            queryset = queryset.filter(square_meters__gte=square_meters)
        if year_built:
            queryset = queryset.filter(year_built__gte=year_built)
        if parking_spaces:
            queryset = queryset.filter(parking_spaces__gte=parking_spaces)
        if minimum_lease_months:
            # When minimum_lease_months is specified, ONLY show rental properties
            # Exclude all sale-only properties
            queryset = queryset.filter(
                rental_price__isnull=False  # Must be a rental property
            ).filter(
                Q(minimum_lease_months__lte=minimum_lease_months) |  # Rentals with acceptable lease
                Q(
                    Q(minimum_lease_months__isnull=True) | Q(minimum_lease_months=0)  # Rentals with no minimum lease
                )
            )
        
        # Features and amenities
        features = self.request.GET.getlist('features')
        if features:
            for feature in features:
                queryset = queryset.filter(propertyfeature_set__feature=feature)
        
        furnished = self.request.GET.get('furnished')
        pet_friendly = self.request.GET.get('pet_friendly')
        garage = self.request.GET.get('garage')
        pool = self.request.GET.get('pool')
        garden = self.request.GET.get('garden')
        is_featured = self.request.GET.get('is_featured')
        
        if furnished:
            queryset = queryset.filter(furnished=True)
        if pet_friendly:
            queryset = queryset.filter(pet_friendly=True)
        if garage:
            queryset = queryset.filter(garage=True)
        if pool:
            queryset = queryset.filter(pool=True)
        if garden:
            queryset = queryset.filter(garden=True)
        if is_featured:
            queryset = queryset.filter(is_featured=True)
        
        # Sorting
        sort = self.request.GET.get('sort', '-created_at')
        if sort == 'newest':
            queryset = queryset.order_by('-created_at')
        elif sort == 'oldest':
            queryset = queryset.order_by('created_at')
        elif sort == 'sale_price_low':
            queryset = queryset.filter(sale_price__isnull=False).order_by('sale_price')
        elif sort == 'sale_price_high':
            queryset = queryset.filter(sale_price__isnull=False).order_by('-sale_price')
        elif sort == 'rent_price_low':
            queryset = queryset.filter(rental_price__isnull=False).order_by('rental_price')
        elif sort == 'rent_price_high':
            queryset = queryset.filter(rental_price__isnull=False).order_by('-rental_price')
        elif sort == 'price_low':
            queryset = queryset.filter(
                Q(sale_price__isnull=False) | Q(rental_price__isnull=False)
            ).order_by('sale_price', 'rental_price')
        elif sort == 'price_high':
            queryset = queryset.filter(
                Q(sale_price__isnull=False) | Q(rental_price__isnull=False)
            ).order_by('-sale_price', '-rental_price')
        elif sort == 'bedrooms':
            queryset = queryset.order_by('-bedrooms')
        elif sort == 'bathrooms':
            queryset = queryset.order_by('-bathrooms')
        elif sort == 'square_meters':
            queryset = queryset.order_by('-square_meters')
        elif sort == 'year_built':
            queryset = queryset.order_by('-year_built')
        elif sort == 'title_asc':
            queryset = queryset.order_by('title')
        elif sort == 'title_desc':
            queryset = queryset.order_by('-title')
        else:
            queryset = queryset.order_by('-created_at')
        
        # Add favorite status annotation for authenticated users
        if self.request.user.is_authenticated:
            from apps.favorites.models import Favorite
            queryset = queryset.annotate(
                is_favorite=Case(
                    When(
                        id__in=Favorite.objects.filter(user=self.request.user).values('listing_id'),
                        then=True
                    ),
                    default=False,
                    output_field=BooleanField()
                )
            )
        
        return queryset.select_related('user', 'property_type', 'availability').prefetch_related('images', 'propertyfeature_set')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Extract multiple values properly from QueryDict
        selected_availability = self.request.GET.getlist('availability')
        selected_property_type = self.request.GET.getlist('property_type')
        
        # Get filter options
        context.update({
            'property_types': PropertyType.objects.all(),
            'availabilities': Availability.objects.all(),
            'features': PropertyFeature.objects.values_list('feature', flat=True).distinct(),
            'selected_availability': selected_availability,
            'selected_property_type': selected_property_type,
        })
        
        # Save search history for authenticated users
        if self.request.user.is_authenticated:
            self.save_search_history()
        
        return context
    
    def save_search_history(self):
        """Save search to history"""
        search_params = dict(self.request.GET)
        # Remove pagination params
        search_params.pop('page', None)
        
        SearchHistory.objects.create(
            user=self.request.user,
            search_params=search_params,
            ip_address=get_client_ip(self.request)
        )


class SavedSearchListView(LoginRequiredMixin, ListView):
    """List user's saved searches"""
    model = SavedSearch
    template_name = 'apps/search/saved_searches.html'
    context_object_name = 'saved_searches'
    paginate_by = 20
    
    def get_queryset(self):
        return SavedSearch.objects.filter(user=self.request.user).order_by('-created_at')


class SavedSearchCreateView(LoginRequiredMixin, CreateView):
    """Create a saved search"""
    model = SavedSearch
    template_name = 'apps/search/save_search.html'
    fields = ['name', 'email_alerts']
    success_url = reverse_lazy('search:saved_searches')
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        form.instance.search_params = json.loads(self.request.POST.get('search_params', '{}'))
        messages.success(self.request, 'Search saved successfully!')
        return super().form_valid(form)


class SavedSearchUpdateView(LoginRequiredMixin, UpdateView):
    """Update a saved search"""
    model = SavedSearch
    template_name = 'apps/search/edit_search.html'
    fields = ['name', 'email_alerts']
    success_url = reverse_lazy('search:saved_searches')
    
    def get_queryset(self):
        return SavedSearch.objects.filter(user=self.request.user)
    
    def form_valid(self, form):
        messages.success(self.request, 'Search updated successfully!')
        return super().form_valid(form)


class SavedSearchDeleteView(LoginRequiredMixin, DeleteView):
    """Delete a saved search"""
    model = SavedSearch
    template_name = 'apps/search/delete_search.html'
    success_url = reverse_lazy('search:saved_searches')
    
    def get_queryset(self):
        return SavedSearch.objects.filter(user=self.request.user)
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Search deleted successfully!')
        return super().delete(request, *args, **kwargs)


class SearchHistoryView(LoginRequiredMixin, ListView):
    """View search history"""
    model = SearchHistory
    template_name = 'apps/search/search_history.html'
    context_object_name = 'search_history'
    paginate_by = 50
    
    def get_queryset(self):
        return SearchHistory.objects.filter(user=self.request.user).order_by('-created_at')


class PopularSearchesView(TemplateView):
    """Show popular searches"""
    template_name = 'apps/search/popular_searches.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get popular searches from last 30 days
        thirty_days_ago = timezone.now() - timedelta(days=30)
        
        popular_searches = SearchHistory.objects.filter(
            created_at__gte=thirty_days_ago
        ).values('search_params').annotate(
            search_count=Count('id')
        ).order_by('-search_count')[:20]
        
        context['popular_searches'] = popular_searches
        return context


# AJAX Views
@login_required
@require_POST
def save_search(request):
    """Save current search via AJAX"""
    try:
        search_params = json.loads(request.body)
        search_name = search_params.get('name', 'Saved Search')
        email_alerts = search_params.get('email_alerts', False)
        
        saved_search = SavedSearch.objects.create(
            user=request.user,
            name=search_name,
            search_params=search_params,
            email_alerts=email_alerts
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


@login_required
@require_POST
def run_saved_search(request, search_id):
    """Run a saved search"""
    try:
        saved_search = get_object_or_404(SavedSearch, id=search_id, user=request.user)
        
        # Redirect to search page with saved parameters
        search_url = reverse('search:search')
        params = saved_search.search_params
        
        if params:
            query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
            search_url += f"?{query_string}"
        
        return JsonResponse({
            'success': True,
            'redirect_url': search_url
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def toggle_email_alerts(request, search_id):
    """Toggle email alerts for a saved search"""
    try:
        saved_search = get_object_or_404(SavedSearch, id=search_id, user=request.user)
        saved_search.email_alerts = not saved_search.email_alerts
        saved_search.save()
        
        return JsonResponse({
            'success': True,
            'email_alerts': saved_search.email_alerts,
            'message': f'Email alerts {"enabled" if saved_search.email_alerts else "disabled"}'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


def search_suggestions(request):
    """Provide search suggestions"""
    query = request.GET.get('q', '')
    if len(query) < 2:
        return JsonResponse({'suggestions': []})
    
    # Get city suggestions
    cities = Listing.objects.filter(
        city__icontains=query,
        is_active=True
    ).values_list('city', flat=True).distinct()[:10]
    
    # Get state suggestions
    states = Listing.objects.filter(
        state__icontains=query,
        is_active=True
    ).values_list('state', flat=True).distinct()[:10]
    
    # Get property type suggestions
    property_types = PropertyType.objects.filter(
        name__icontains=query
    ).values_list('name', flat=True)[:10]
    
    suggestions = list(cities) + list(states) + list(property_types)
    
    return JsonResponse({'suggestions': list(set(suggestions))})


def search(request):
    """Legacy search view - redirect to class-based view"""
    return SearchView.as_view()(request)
