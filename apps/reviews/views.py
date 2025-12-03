from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import CreateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

from .models import PropertyReview
from apps.core.models import Listing


def index(request):
    return render(request, 'reviews/index.html')


class PropertyReviewCreateView(LoginRequiredMixin, CreateView):
    """Create a property review"""
    model = PropertyReview
    template_name = 'reviews/create_property_review.html'
    fields = ['rating', 'title', 'comment']
    
    def get_success_url(self):
        listing = get_object_or_404(Listing, id=self.kwargs['listing_id'], is_active=True)
        return reverse_lazy('listings:detail', kwargs={'slug': listing.slug})
    
    def dispatch(self, request, *args, **kwargs):
        listing = get_object_or_404(Listing, id=kwargs['listing_id'], is_active=True)
        
        # Check if user owns the property
        if listing.user == request.user:
            messages.error(request, "You cannot review your own property.")
            return redirect('listings:detail', slug=listing.slug)
        
        # Check if user has already reviewed this property
        if PropertyReview.objects.filter(listing=listing, user=request.user).exists():
            messages.error(request, "You have already reviewed this property.")
            return redirect('listings:detail', slug=listing.slug)
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['listing'] = get_object_or_404(Listing, id=self.kwargs['listing_id'], is_active=True)
        return context
    
    def form_valid(self, form):
        listing = get_object_or_404(Listing, id=self.kwargs['listing_id'], is_active=True)
        form.instance.listing = listing
        form.instance.user = self.request.user
        messages.success(self.request, 'Your review has been submitted successfully!')
        return super().form_valid(form)


class PropertyReviewDeleteView(LoginRequiredMixin, DeleteView):
    """Delete a property review"""
    model = PropertyReview
    template_name = 'reviews/delete_property_review.html'
    
    def get_success_url(self):
        listing = get_object_or_404(Listing, id=self.kwargs['listing_id'], is_active=True)
        return reverse_lazy('listings:detail', kwargs={'slug': listing.slug})
    
    def get_queryset(self):
        return PropertyReview.objects.filter(user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['listing'] = get_object_or_404(Listing, id=self.kwargs['listing_id'], is_active=True)
        return context


@login_required
@require_POST
def update_review_helpful(request, review_id):
    """Update helpful count for a review"""
    try:
        review = get_object_or_404(PropertyReview, id=review_id)
        
        # You might want to track which users found reviews helpful
        # For now, just return success
        return JsonResponse({
            'success': True,
            'message': 'Thank you for your feedback!'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)
