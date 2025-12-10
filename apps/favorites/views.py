from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.conf import settings
import json

from .models import Favorite
from apps.core.models import Listing


class FavoriteListView(LoginRequiredMixin, ListView):
    """List user's favorite properties"""
    model = Favorite
    template_name = 'apps/favorites/list.html'
    context_object_name = 'favorites'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Favorite.objects.filter(
            user=self.request.user
        ).select_related('listing', 'listing__user', 'listing__property_type').prefetch_related('listing__images')
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(listing__title__icontains=search) |
                Q(listing__description__icontains=search) |
                Q(listing__address__icontains=search) |
                Q(listing__city__icontains=search) |
                Q(notes__icontains=search)
            )
        
        # Property type filter
        property_type = self.request.GET.get('property_type')
        if property_type:
            queryset = queryset.filter(listing__property_type_id=property_type)
        
        # Sorting
        sort = self.request.GET.get('sort', '-created_at')
        if sort == 'newest':
            queryset = queryset.order_by('-listing__created_at')
        elif sort == 'oldest':
            queryset = queryset.order_by('listing__created_at')
        elif sort == 'sale_price_low':
            queryset = queryset.filter(listing__sale_price__isnull=False).order_by('listing__sale_price')
        elif sort == 'sale_price_high':
            queryset = queryset.filter(listing__sale_price__isnull=False).order_by('-listing__sale_price')
        elif sort == 'rent_price_low':
            queryset = queryset.filter(listing__rental_price__isnull=False).order_by('listing__rental_price')
        elif sort == 'rent_price_high':
            queryset = queryset.filter(listing__rental_price__isnull=False).order_by('-listing__rental_price')
        elif sort == 'title_asc':
            queryset = queryset.order_by('listing__title')
        elif sort == 'title_desc':
            queryset = queryset.order_by('-listing__title')
        elif sort == 'bedrooms':
            queryset = queryset.order_by('-listing__bedrooms')
        elif sort == 'bathrooms':
            queryset = queryset.order_by('-listing__bathrooms')
        elif sort == 'square_meters':
            queryset = queryset.order_by('-listing__square_meters')
        elif sort == 'year_built':
            queryset = queryset.order_by('-listing__year_built')
        elif sort == 'price_low':
            queryset = queryset.filter(
                Q(listing__sale_price__isnull=False) | Q(listing__rental_price__isnull=False)
            ).order_by('listing__sale_price', 'listing__rental_price')
        elif sort == 'price_high':
            queryset = queryset.filter(
                Q(listing__sale_price__isnull=False) | Q(listing__rental_price__isnull=False)
            ).order_by('-listing__sale_price', '-listing__rental_price')
        elif sort == 'title':
            queryset = queryset.order_by('listing__title')
        else:
            queryset = queryset.order_by(sort)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['unread_count'] = self.get_queryset().filter(price_changed=True).count()
        return context


class FavoriteDetailView(LoginRequiredMixin, DetailView):
    """Detail view for a favorite property"""
    model = Favorite
    template_name = 'apps/favorites/detail.html'
    context_object_name = 'favorite'
    
    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user).select_related('listing', 'listing__user')


class FavoriteCreateView(LoginRequiredMixin, CreateView):
    """Add a property to favorites"""
    model = Favorite
    template_name = 'apps/favorites/create.html'
    fields = ['notes']
    success_url = reverse_lazy('favorites:list')
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        listing_id = self.request.POST.get('listing_id')
        
        if listing_id:
            listing = get_object_or_404(Listing, id=listing_id, is_active=True)
            form.instance.listing = listing
            messages.success(self.request, 'Property added to favorites!')
        else:
            form.add_error(None, 'Property ID is required')
            return self.form_invalid(form)
        
        return super().form_valid(form)


class FavoriteUpdateView(LoginRequiredMixin, UpdateView):
    """Update favorite notes"""
    model = Favorite
    template_name = 'apps/favorites/edit.html'
    fields = ['notes']
    success_url = reverse_lazy('favorites:list')
    
    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user)
    
    def form_valid(self, form):
        messages.success(self.request, 'Favorite updated successfully!')
        return super().form_valid(form)


class FavoriteDeleteView(LoginRequiredMixin, DeleteView):
    """Remove a property from favorites"""
    model = Favorite
    template_name = 'apps/favorites/delete.html'
    success_url = reverse_lazy('favorites:list')
    
    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user)
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Property removed from favorites!')
        return super().delete(request, *args, **kwargs)


# AJAX Views
@login_required
@require_POST
def toggle_favorite(request, listing_id):
    """Toggle property favorite status via AJAX"""
    try:
        listing = get_object_or_404(Listing, id=listing_id, is_active=True)
        
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            listing=listing
        )
        
        if not created:
            favorite.delete()
            is_favorited = False
            message = 'Property removed from favorites'
        else:
            is_favorited = True
            message = 'Property added to favorites'
        
        return JsonResponse({
            'success': True,
            'is_favorited': is_favorited,
            'message': message
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def update_notes_by_listing(request):
    """Update favorite notes via AJAX using listing_id"""
    try:
        listing_id = request.POST.get('listing_id')
        notes = request.POST.get('notes', '')
        
        if not listing_id:
            return JsonResponse({
                'success': False,
                'message': 'Listing ID is required'
            }, status=400)
        
        # Get or create the favorite
        from apps.core.models import Listing
        listing = get_object_or_404(Listing, id=listing_id, is_active=True)
        
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            listing=listing
        )
        
        favorite.notes = notes
        favorite.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Notes updated successfully',
            'favorite_id': favorite.id,
            'created': created
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def update_notes(request, favorite_id):
    """Update favorite notes via AJAX"""
    try:
        favorite = get_object_or_404(Favorite, id=favorite_id, user=request.user)
        notes = request.POST.get('notes', '')
        
        favorite.notes = notes
        favorite.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Notes updated successfully'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def set_price_alert(request, favorite_id):
    """Set price alert for a favorite property"""
    try:
        favorite = get_object_or_404(Favorite, id=favorite_id, user=request.user)
        
        alert_type = request.POST.get('alert_type', 'price_drop')
        price_threshold = request.POST.get('price_threshold')
        email_notification = request.POST.get('email_notification', 'true') == 'true'
        push_notification = request.POST.get('push_notification', 'false') == 'true'
        
        # Save alert settings (you might want to create a separate model for this)
        alert_data = {
            'alert_type': alert_type,
            'price_threshold': price_threshold,
            'email_notification': email_notification,
            'push_notification': push_notification
        }
        
        favorite.alert_settings = alert_data
        favorite.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Price alert set successfully'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
def export_favorites(request):
    """Export favorites to CSV"""
    try:
        import csv
        from django.http import HttpResponse
        
        favorites = Favorite.objects.filter(user=request.user).select_related('listing')
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="favorites_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Property Title', 'Sale Price', 'Rent Price', 'Bedrooms', 'Bathrooms', 'Square Meters',
            'Address', 'City', 'State', 'Property Type', 'Agent Username', 'Website Page', 'Date Added', 'Notes',
        ])
        
        for favorite in favorites:
            listing = favorite.listing
            # Generate website page URL
            website_page = f"{getattr(settings, 'SITE_URL', 'http://localhost:8000')}{listing.get_absolute_url()}"
            
            writer.writerow([
                listing.title,
                listing.sale_price or '',
                listing.rental_price or '',
                listing.bedrooms or '',
                listing.bathrooms or '',
                listing.square_meters or '',
                listing.address,
                listing.city,
                listing.state,
                listing.property_type.name if listing.property_type else '',
                listing.user.username if listing.user else '',
                website_page,
                favorite.created_at.strftime('%Y-%m-%d'),
                favorite.notes or ''
            ])
        
        return response
    
    except Exception as e:
        messages.error(request, 'Failed to export favorites. Please try again.')
        return redirect('favorites:list')


def index(request):
    """Legacy index view - redirect to favorites list"""
    return FavoriteListView.as_view()(request)
