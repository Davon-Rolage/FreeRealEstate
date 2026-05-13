from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Case, When, BooleanField
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.decorators.http import require_http_methods
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from rest_framework.authtoken.models import Token

from django.core.cache import cache
from apps.listings.models import Listing, PropertyType, Availability, ListingImage, PropertyFeature
from apps.favorites.models import Favorite
from apps.listings.forms import ListingForm
from utils.helpers import create_thumbnail
from utils.validators import validate_image_upload
from utils.mixins import OwnerRequiredMixin, AjaxFormMixin
from utils.cache_utils import (
    listing_detail_cache_key,
    listing_filters_cache_key,
    property_types_cache_key,
    availabilities_cache_key,
    CACHE_TTL_SHORT,
    CACHE_TTL_MEDIUM,
    CACHE_TTL_LONG,
)


def token_required(f):
    """Decorator to require token authentication for API views"""
    @wraps(f)
    def wrap(request, *args, **kwargs):
        # Get token from Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header or not auth_header.startswith('Token '):
            return JsonResponse({'error': 'Authentication token required'}, status=401)
        
        token_key = auth_header.split(' ')[1]
        try:
            token = Token.objects.get(key=token_key)
            request.user = token.user
        except Token.DoesNotExist:
            return JsonResponse({'error': 'Invalid token'}, status=401)
        
        return f(request, *args, **kwargs)
    return wrap


def optional_token_auth(f):
    """Decorator to optionally authenticate user via token if provided"""
    @wraps(f)
    def wrap(request, *args, **kwargs):
        # Check for token authentication (optional)
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if auth_header and auth_header.startswith('Token '):
            token_key = auth_header.split(' ')[1]
            try:
                token = Token.objects.get(key=token_key)
                request.user = token.user
            except Token.DoesNotExist:
                pass  # Continue without authentication
        
        return f(request, *args, **kwargs)
    return wrap


class IndexView(ListView):
    """Home page view with featured properties"""
    model = Listing
    template_name = 'apps/listings/index.html'
    context_object_name = 'featured_listings'
    paginate_by = 6
    
    def get_queryset(self):
        # Base queryset - only public listings for regular users, all for superusers
        if self.request.user.is_superuser:
            return Listing.objects.filter(
                is_active=True,
                is_featured=True
            ).select_related('user', 'property_type', 'availability').prefetch_related('images')
        else:
            return Listing.objects.filter(
                is_active=True,
                is_featured=True,
                is_public=True
            ).select_related('user', 'property_type', 'availability').prefetch_related('images')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Build cache key based on user type (public vs all)
        cache_prefix = 'superuser' if self.request.user.is_superuser else 'public'
        cache_key = f"index_stats:{cache_prefix}"
        
        stats = cache.get(cache_key)
        if stats is None:
            if self.request.user.is_superuser:
                stats = {
                    'total_listings': Listing.objects.filter(is_active=True).count(),
                    'total_agents': Listing.objects.filter(is_active=True).values('user').distinct().count(),
                    'total_cities': Listing.objects.filter(is_active=True).values('city').distinct().count(),
                }
            else:
                stats = {
                    'total_listings': Listing.objects.filter(is_active=True, is_public=True).count(),
                    'total_agents': Listing.objects.filter(is_active=True, is_public=True).values('user').distinct().count(),
                    'total_cities': Listing.objects.filter(is_active=True, is_public=True).values('city').distinct().count(),
                }
            cache.set(cache_key, stats, CACHE_TTL_MEDIUM)
        
        # Property types rarely change — cache them
        property_types = cache.get(property_types_cache_key())
        if property_types is None:
            property_types = list(PropertyType.objects.all())
            cache.set(property_types_cache_key(), property_types, CACHE_TTL_LONG)
        
        context.update({
            **stats,
            'property_types': property_types,
        })
        return context


class ListingListView(ListView):
    """List all properties with filtering and search"""
    model = Listing
    template_name = 'apps/listings/list.html'
    context_object_name = 'listings'
    paginate_by = 12
    
    def get_queryset(self):
        # Base queryset - only public listings for regular users, all for superusers
        if self.request.user.is_superuser:
            queryset = Listing.objects.filter(is_active=True)
        else:
            queryset = Listing.objects.filter(is_active=True, is_public=True)
        
        # Search functionality
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(address__icontains=search_query) |
                Q(city__icontains=search_query) |
                Q(state__icontains=search_query)
            )
        
        # Property type filter
        property_type = self.request.GET.get('property_type')
        if property_type:
            # Try to get by ID first, if that fails try by name
            try:
                queryset = queryset.filter(property_type_id=int(property_type))
            except ValueError:
                queryset = queryset.filter(property_type__name__iexact=property_type)
        
        # Bedrooms filter
        bedrooms = self.request.GET.get('bedrooms')
        if bedrooms:
            queryset = queryset.filter(bedrooms__gte=bedrooms)
        
        # Bathrooms filter
        bathrooms = self.request.GET.get('bathrooms')
        if bathrooms:
            queryset = queryset.filter(bathrooms__gte=bathrooms)
        
        # Price filters
        min_price = self.request.GET.get('min_sale_price')
        max_price = self.request.GET.get('max_sale_price')
        if min_price:
            queryset = queryset.filter(sale_price__gte=min_price)
        if max_price:
            queryset = queryset.filter(sale_price__lte=max_price)
        
        # Square meters filter
        square_meters = self.request.GET.get('square_meters')
        if square_meters:
            queryset = queryset.filter(square_meters__gte=square_meters)
        
        # City filter
        city = self.request.GET.get('city')
        if city:
            queryset = queryset.filter(city__icontains=city)

        # Feature filters
        furnished = self.request.GET.get('furnished')
        if furnished:
            queryset = queryset.filter(furnished=True)
        
        pet_friendly = self.request.GET.get('pet_friendly')
        if pet_friendly:
            queryset = queryset.filter(pet_friendly=True)
        
        featured = self.request.GET.get('featured')
        if featured:
            queryset = queryset.filter(is_featured=True)
        
        # Agent filter (by username)
        agent = self.request.GET.get('agent')
        if agent:
            queryset = queryset.filter(user__username=agent)
        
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
            queryset = queryset.filter(rent_price__isnull=False).order_by('rent_price')
        elif sort == 'rent_price_high':
            queryset = queryset.filter(rent_price__isnull=False).order_by('-rent_price')
        elif sort == 'price_low':
            queryset = queryset.filter(
                Q(sale_price__isnull=False) | Q(rent_price__isnull=False)
            ).order_by('sale_price', 'rent_price')
        elif sort == 'price_high':
            queryset = queryset.filter(
                Q(sale_price__isnull=False) | Q(rent_price__isnull=False)
            ).order_by('-sale_price', '-rent_price')
        elif sort == 'title':
            queryset = queryset.order_by('title')
        else:
            queryset = queryset.order_by(sort)
        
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
        
        return queryset.select_related('user', 'property_type', 'availability').prefetch_related('images')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'property_types': PropertyType.objects.all(),
            'availabilities': Availability.objects.all().order_by('id'),
        })
        
        # Add agent filter info to context
        agent_username = self.request.GET.get('agent')
        if agent_username:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            try:
                agent_user = User.objects.get(username=agent_username)
                context['filtered_agent'] = agent_user
            except User.DoesNotExist:
                pass
        
        return context


class ListingDetailView(DetailView):
    """Detail view for a single property"""
    model = Listing
    template_name = 'apps/listings/detail.html'
    context_object_name = 'listing'
    
    def get_queryset(self):
        return Listing.objects.filter(is_active=True).select_related(
            'user', 'user__agent_profile', 'user__agent_profile__agency',
            'property_type', 'availability'
        ).prefetch_related('images', 'propertyfeature_set')
    
    def dispatch(self, request, *args, **kwargs):
        """Check access permissions for hidden listings"""
        obj = self.get_object()
        
        # If listing is not public, check if user has access
        if not obj.is_public:
            if not request.user.is_authenticated:
                login_url = reverse('account_login')
                next_url = request.path
                return redirect(f'{login_url}?next={next_url}')
            if not (request.user.is_superuser or request.user == obj.user):
                raise PermissionDenied(_("You don't have permission to view this listing."))
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        listing = self.get_object()
        
        # Track unique views using session
        session_key = f'viewed_listing_{listing.id}'
        if not self.request.session.get(session_key):
            listing.view_count += 1
            listing.save(update_fields=['view_count'])
            self.request.session[session_key] = True
        
        # Check if user has favorited this listing and get notes
        if self.request.user.is_authenticated:
            from apps.favorites.models import Favorite
            favorite = Favorite.objects.filter(
                user=self.request.user,
                listing=listing
            ).first()
            context['is_favorite'] = favorite is not None
            context['favorite_notes'] = favorite.notes if favorite else ''
        
        return context


class ListingCreateView(LoginRequiredMixin, AjaxFormMixin, CreateView):
    """Create a new property listing"""
    model = Listing
    template_name = 'apps/listings/create.html'
    form_class = ListingForm
    
    def dispatch(self, request, *args, **kwargs):
        """Allow both agents and superusers to create listings"""
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not (request.user.is_agent or request.user.is_superuser):
            messages.error(request, _("You need to be an agent to access this page."))
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'property_types': PropertyType.objects.all(),
            'availabilities': Availability.objects.all().order_by('id'),
            'current_year': 2026,  # Or use current year dynamically
        })
        return context
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        try:
            # Save the form first to ensure the object is created
            self.object = form.save()
            
            # Handle property features
            features = self.request.POST.getlist('features')
            icons = self.request.POST.getlist('feature_icons')
            
            # Check if we have ordered features
            features_order = self.request.POST.get('features_order', '')
            icons_order = self.request.POST.get('feature_icons_order', '')
            
            if features_order:
                # Use ordered features
                features = features_order.split(',') if features_order else []
                icons = icons_order.split(',') if icons_order else []
                
                for index, (feature, icon) in enumerate(zip(features, icons)):
                    if feature.strip():  # Only save if feature is not empty
                        PropertyFeature.objects.create(
                            listing=self.object,
                            feature=feature.strip(),
                            icon=icon.strip() if icon else '',
                            order=index  # Save the order
                        )
            else:
                # Fallback to original method if no order provided
                for index, (feature, icon) in enumerate(zip(features, icons)):
                    if feature.strip():  # Only save if feature is not empty
                        PropertyFeature.objects.create(
                            listing=self.object,
                            feature=feature.strip(),
                            icon=icon.strip() if icon else '',
                            order=index  # Save the order
                        )
            
            # Handle image uploads
            images = self.request.FILES.getlist('images')
            
            if images:
                from apps.listings.models import ListingImage
                for i, image in enumerate(images):
                    try:
                        validate_image_upload(image)
                    except Exception as e:
                        messages.warning(
                            self.request,
                            _('Skipped invalid image: %(error)s') % {'error': str(e)}
                        )
                        continue

                    try:
                        # Create image instance
                        img_instance = ListingImage.objects.create(
                            listing=self.object,
                            image_file=image,
                            caption=f"Listing image {i+1} for {self.object.title}",
                            is_primary=(i == 0)  # First image is primary
                        )
                    except Exception as img_error:
                        # Continue with other images even if one fails
                        continue
            
            messages.success(self.request, _("Property listing created successfully!"))
            
            return HttpResponseRedirect(self.get_success_url())
        except Exception as e:
            messages.error(self.request, _(f'Error creating property: {str(e)}'))
            return self.form_invalid(form)
    
    def get_success_url(self):
        if not self.object or not self.object.slug:
            raise ValueError(_("Object not saved properly - no slug available"))
        return reverse('listings:detail', kwargs={'slug': self.object.slug})
    
    def form_invalid(self, form):
        messages.error(self.request, _('Please correct the errors below.'))
        return super().form_invalid(form)


class ListingUpdateView(OwnerRequiredMixin, AjaxFormMixin, UpdateView):
    """Update an existing property listing"""
    model = Listing
    template_name = 'apps/listings/edit.html'
    form_class = ListingForm
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'listing': self.object,  # Explicitly add the listing object
            'property_types': PropertyType.objects.all(),
            'availabilities': Availability.objects.all().order_by('id'),
            'current_year': 2025,
        })
        return context
    
    def form_valid(self, form):
        # Save the form first
        self.object = form.save()
        
        # Handle property features - clear existing and add new
        PropertyFeature.objects.filter(listing=self.object).delete()
        
        # Check if we have ordered features
        features_order = self.request.POST.get('features_order', '')
        icons_order = self.request.POST.get('feature_icons_order', '')
        
        if features_order:
            # Use ordered features
            features = features_order.split(',') if features_order else []
            icons = icons_order.split(',') if icons_order else []
            
            for index, (feature, icon) in enumerate(zip(features, icons)):
                if feature.strip():  # Only save if feature is not empty
                    PropertyFeature.objects.create(
                        listing=self.object,
                        feature=feature.strip(),
                        icon=icon.strip() if icon else '',
                        order=index  # Save the order
                    )
        else:
            # Fallback to original method if no order provided
            features = self.request.POST.getlist('features')
            icons = self.request.POST.getlist('feature_icons')
            
            for index, (feature, icon) in enumerate(zip(features, icons)):
                if feature.strip():  # Only save if feature is not empty
                    PropertyFeature.objects.create(
                        listing=self.object,
                        feature=feature.strip(),
                        icon=icon.strip() if icon else '',
                        order=index  # Save the order
                    )
        
        # Handle images marked for deletion
        images_to_delete = self.request.POST.getlist('images_to_delete')
        if images_to_delete:
            from apps.listings.models import ListingImage
            for image_id in images_to_delete:
                try:
                    image = ListingImage.objects.get(id=image_id, listing=self.object)
                    image.delete()
                except ListingImage.DoesNotExist:
                    # Image might have been already deleted or doesn't belong to this listing
                    pass
        
        # Handle image ordering
        image_order = self.request.POST.get('image_order', '')
        if image_order:
            from apps.listings.models import ListingImage
            image_ids = image_order.split(',')
            for index, image_id in enumerate(image_ids):
                try:
                    image = ListingImage.objects.get(id=image_id, listing=self.object)
                    image.order = index
                    image.save(update_fields=['order'])
                except (ListingImage.DoesNotExist, ValueError):
                    continue
        
        # Handle new image uploads
        images = self.request.FILES.getlist('images')
        if images:
            from apps.listings.models import ListingImage
            # Check image limit
            current_count = self.object.images.count()
            max_images = 10
            
            if current_count + len(images) > max_images:
                messages.error(self.request, _('Maximum of %(max)s images allowed') % {'max': max_images})
                return self.form_invalid(form)
            
            # Get the current max order value
            from django.db.models import Max
            max_order = self.object.images.aggregate(Max('order'))['order__max'] or 0
            
            for i, image in enumerate(images):
                try:
                    validate_image_upload(image)
                except Exception as e:
                    messages.warning(
                        self.request,
                        _('Skipped invalid image: %(error)s') % {'error': str(e)}
                    )
                    continue

                try:
                    # Create image instance
                    img_instance = ListingImage.objects.create(
                        listing=self.object,
                        image_file=image,
                        caption=f"Listing image {i+1} for {self.object.title}",
                        order=max_order + i + 1
                    )
                except Exception as img_error:
                    # Continue with other images even if one fails
                    continue
        
        messages.success(self.request, _('Property listing updated successfully!'))
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('listings:detail', kwargs={'slug': self.object.slug})


class MyListingsView(LoginRequiredMixin, ListView):
    """List current user's property listings (or all listings for superusers)"""
    model = Listing
    template_name = 'apps/listings/my_listings.html'
    context_object_name = 'listings'
    paginate_by = 12
    
    def dispatch(self, request, *args, **kwargs):
        """Allow both agents and superusers to access listings"""
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not (request.user.is_agent or request.user.is_superuser):
            messages.error(request, _("You need to be an agent to access this page."))
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        # Superusers can see all listings, agents see only their own
        if self.request.user.is_superuser:
            return Listing.objects.select_related('property_type', 'availability').prefetch_related('images')
        else:
            return Listing.objects.filter(
                user=self.request.user
            ).select_related('property_type', 'availability').prefetch_related('images')


class CompareListingsView(ListView):
    """Compare multiple properties"""
    model = Listing
    template_name = 'apps/listings/compare.html'
    context_object_name = 'listings'
    
    def get_queryset(self):
        listing_slugs = self.request.GET.get('slugs', '').split(',')
        if not listing_slugs or listing_slugs == ['']:
            return Listing.objects.none()
        
        try:
            return Listing.objects.filter(
                slug__in=listing_slugs,
                is_active=True
            ).select_related('user', 'property_type', 'availability').prefetch_related('images', 'propertyfeature_set')
        except (ValueError, TypeError):
            return Listing.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        listings = context.get('listings', [])
        context['has_sale_price'] = any(listing.sale_price for listing in listings)
        context['has_rent_price'] = any(listing.rent_price for listing in listings)
        context['has_min_lease'] = any(listing.minimum_lease_months for listing in listings)
        context['has_availability'] = any(listing.availability for listing in listings)
        return context


# AJAX Views
@login_required
@require_POST
def toggle_favorite(request, listing_id):
    """Toggle property favorite status"""
    try:
        listing = get_object_or_404(Listing, id=listing_id, is_active=True)
        from apps.favorites.models import Favorite
        
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            listing=listing
        )
        
        if not created:
            favorite.delete()
            is_favorited = False
        else:
            is_favorited = True
        
        return JsonResponse({
            'success': True,
            'is_favorited': is_favorited,
            'message': _('Added to favorites') if is_favorited else _('Removed from favorites')
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@csrf_exempt
@login_required
def upload_images(request):
    """Handle image uploads for listings"""
    if request.method == 'POST' and request.FILES.get('images'):
        listing_id = request.POST.get('listing_id')
        if not listing_id:
            return JsonResponse({'success': False, 'message': 'Listing ID required'}, status=400)
        
        try:
            # Allow superusers or listing owners to upload images
            if request.user.is_superuser:
                listing = get_object_or_404(Listing, id=listing_id)
            else:
                listing = get_object_or_404(Listing, id=listing_id, user=request.user)
            
            uploaded_files = request.FILES.getlist('images')
            
            images = []
            # Get the current max order value
            from django.db.models import Max
            max_order = listing.images.aggregate(Max('order'))['order__max'] or 0
            
            for i, image_file in enumerate(uploaded_files):
                try:
                    validate_image_upload(image_file)
                except Exception as e:
                    return JsonResponse({
                        'success': False,
                        'message': str(e)
                    }, status=400)

                # Create thumbnail
                thumbnail_path = create_thumbnail(image_file)
                
                image = ListingImage.objects.create(
                    listing=listing,
                    image_file=image_file,
                    caption=f'Image {i + 1}',
                    is_primary=(i == 0 and listing.images.count() == 0),
                    order=max_order + i + 1
                )
                images.append({
                    'id': image.id,
                    'url': image.image_file.url,
                    'caption': image.caption
                })
            
            return JsonResponse({
                'success': True,
                'images': images
            })
        
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=400)


@login_required
@require_POST
def delete_image(request, image_id):
    """Delete an image from a listing"""
    try:
        # Allow superusers or listing owners to delete images
        if request.user.is_superuser:
            image = get_object_or_404(ListingImage, id=image_id)
        else:
            image = get_object_or_404(ListingImage, id=image_id, listing__user=request.user)
        image.delete()
        return JsonResponse({
            'success': True,
            'message': _('Image deleted successfully')
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


class ListingDeleteView(OwnerRequiredMixin, DeleteView):
    """Delete a property listing"""
    model = Listing
    template_name = 'apps/listings/confirm_delete.html'
    
    def get_success_url(self):
        messages.success(self.request, _('Property listing deleted successfully!'))
        return reverse('listings:my_listings')
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        listing_title = self.object.title
        
        # Delete the listing (images will be deleted due to CASCADE)
        self.object.delete()
        
        messages.success(request, _(f'"{listing_title}" has been deleted successfully.'))
        return HttpResponseRedirect(self.get_success_url())


# Custom error handlers
def custom_404(request, exception):
    return render(request, 'errors/404.html', status=404)


def custom_500(request):
    return render(request, 'errors/500.html', status=500)


def custom_403(request, exception):
    return render(request, 'errors/403.html', status=403)


@csrf_exempt
@require_http_methods(["GET"])
def property_count_api(request):
    """
    API endpoint to return the total count of properties
    Returns JSON with count of all active listings
    """
    try:
        # Count all active properties (public for non-superusers)
        if request.user.is_authenticated and request.user.is_superuser:
            count = Listing.objects.filter(is_active=True).count()
        else:
            count = Listing.objects.filter(is_active=True, is_public=True).count()
        
        return JsonResponse({'count': count})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def _build_property_data(listing, request, user_favorites=None):
    """Helper function to build property data dictionary for API responses"""
    sale_price = float(listing.sale_price) if listing.sale_price else None
    rent_price = float(listing.rent_price) if listing.rent_price else None
    
    # Build images list (full URLs)
    images = []
    for img in listing.images.all().order_by('order'):
        if img.image_file:
            images.append(request.build_absolute_uri(img.image_file.url))
    
    # Check if property is favorited and get notes (only if authenticated)
    is_favorited = False
    favorite_notes = ''
    if hasattr(request, 'user') and request.user.is_authenticated:
        if user_favorites is not None and listing.id in user_favorites:
            # Use pre-fetched favorites to avoid database query
            is_favorited = True
            favorite_notes = user_favorites[listing.id] or ''
        else:
            # Fallback to database query for single property detail view
            favorite = Favorite.objects.filter(user=request.user, listing=listing).first()
            is_favorited = favorite is not None
            favorite_notes = favorite.notes if favorite else ''
    
    data = {
        'id': listing.id,
        'title': listing.title,
        'slug': listing.slug,
        'description': listing.description,
        'sale_price': sale_price,
        'rent_price': rent_price,
        'minimum_lease_months': listing.minimum_lease_months,
        'address': listing.address or '',
        'city': listing.city or '',
        'state': listing.state or '',
        'postal_code': listing.postal_code or '',
        'country': listing.country or '',
        'images': images,
        'property_type': {
            'id': listing.property_type.id,
            'name': listing.property_type.name,
            'icon': listing.property_type.icon or '',
        } if listing.property_type else None,
        'availability': {
            'id': listing.availability.id,
            'name': listing.availability.name,
            'code': listing.availability.code,
            'color': listing.availability.color,
        } if listing.availability else None,
        'bedrooms': listing.bedrooms,
        'bathrooms': listing.bathrooms,
        'square_meters': float(listing.square_meters) if listing.square_meters else None,
        'furnished': listing.furnished,
        'pet_friendly': listing.pet_friendly,
        'is_public': listing.is_public,
        'is_featured': listing.is_featured,
        'is_active': listing.is_active,
        'listed_date': listing.listed_date.isoformat(),
        'view_count': listing.view_count,
        'user': {
            'id': listing.user.id,
            'username': listing.user.username,
            'first_name': listing.user.first_name or '',
            'last_name': listing.user.last_name or '',
            'is_agent': listing.user.is_agent,
            'is_superuser': listing.user.is_superuser,
            'is_staff': listing.user.is_staff,
            'agent_profile_id': getattr(listing.user.agent_profile, 'id', None) if hasattr(listing.user, 'agent_profile') else None,
        }
    }
    
    # Add favorite information if available
    if hasattr(request, 'user') and request.user.is_authenticated:
        data['is_favorited'] = is_favorited
        data['favorite_notes'] = favorite_notes
    
    return data


@optional_token_auth
def api_properties(request):
    """API endpoint for properties list (mobile app)"""
    if request.method == 'GET':
        # Pre-fetch user's favorites to avoid N+1 queries (only if authenticated)
        user_favorites = {}
        if hasattr(request, 'user') and request.user.is_authenticated:
            user_favorites = {
                fav.listing_id: fav.notes for fav in Favorite.objects.filter(user=request.user)
            }
        
        # Base queryset - active listings
        if request.user.is_authenticated:
            # For authenticated users, show public listings or their own private listings
            listings = Listing.objects.filter(is_active=True).filter(
                Q(is_public=True) | Q(user=request.user)
            )
        else:
            # For anonymous users, only show public listings
            listings = Listing.objects.filter(is_public=True, is_active=True)
        
        # Apply filters (same logic as SearchView.get_queryset)
        # User/Agent filter - for showing listings by specific agent
        username = request.GET.get('user')
        if username:
            listings = listings.filter(user__username=username)
        
        # Keywords search
        keywords = request.GET.get('keywords')
        if keywords:
            listings = listings.filter(
                Q(title__icontains=keywords) |
                Q(description__icontains=keywords) |
                Q(address__icontains=keywords) |
                Q(city__icontains=keywords) |
                Q(state__icontains=keywords) |
                Q(postal_code__icontains=keywords)
            )
        
        # Property type
        property_types = request.GET.getlist('property_types')
        if property_types:
            try:
                type_ids = [int(pt) for pt in property_types if pt.strip()]
                if type_ids:
                    listings = listings.filter(property_type_id__in=type_ids)
            except ValueError:
                pass
        
        # Availability
        availabilities = request.GET.getlist('availabilities')
        if availabilities:
            try:
                availability_ids = [int(av) for av in availabilities if av.strip()]
                if availability_ids:
                    listings = listings.filter(availability_id__in=availability_ids)
            except ValueError:
                pass
        
        # Price ranges
        min_sale_price = request.GET.get('min_sale_price')
        max_sale_price = request.GET.get('max_sale_price')
        min_rent_price = request.GET.get('min_rent_price')
        max_rent_price = request.GET.get('max_rent_price')
        
        if min_sale_price:
            listings = listings.filter(sale_price__gte=min_sale_price)
        if max_sale_price:
            listings = listings.filter(sale_price__lte=max_sale_price)
        if min_rent_price:
            listings = listings.filter(rent_price__gte=min_rent_price)
        if max_rent_price:
            listings = listings.filter(rent_price__lte=max_rent_price)
        
        # Property details
        bedrooms = request.GET.get('bedrooms')
        bathrooms = request.GET.get('bathrooms')
        square_meters = request.GET.get('square_meters')
        minimum_lease_months = request.GET.get('minimum_lease_months')
        
        if bedrooms:
            listings = listings.filter(bedrooms__gte=bedrooms)
        if bathrooms:
            listings = listings.filter(bathrooms__gte=bathrooms)
        if square_meters:
            listings = listings.filter(square_meters__gte=square_meters)
        if minimum_lease_months:
            listings = listings.filter(
                rent_price__isnull=False
            ).filter(
                Q(minimum_lease_months__lte=minimum_lease_months) |
                Q(minimum_lease_months__isnull=True) |
                Q(minimum_lease_months=0)
            )
        
        # Boolean features
        furnished = request.GET.get('furnished')
        pet_friendly = request.GET.get('pet_friendly')
        is_featured = request.GET.get('is_featured')
        
        if furnished == 'true':
            listings = listings.filter(furnished=True)
        if pet_friendly == 'true':
            listings = listings.filter(pet_friendly=True)
        if is_featured == 'true':
            listings = listings.filter(is_featured=True)
        
        # Sorting
        sort = request.GET.get('sort', '-created_at')
        if sort == 'newest' or sort == '-created_at':
            listings = listings.order_by('-created_at')
        elif sort == 'oldest' or sort == 'created_at':
            listings = listings.order_by('created_at')
        elif sort == 'sale_price_low':
            listings = listings.filter(sale_price__isnull=False).order_by('sale_price')
        elif sort == 'sale_price_high':
            listings = listings.filter(sale_price__isnull=False).order_by('-sale_price')
        elif sort == 'rent_price_low':
            listings = listings.filter(rent_price__isnull=False).order_by('rent_price')
        elif sort == 'rent_price_high':
            listings = listings.filter(rent_price__isnull=False).order_by('-rent_price')
        elif sort == 'bedrooms':
            listings = listings.order_by('-bedrooms')
        elif sort == 'bathrooms':
            listings = listings.order_by('-bathrooms')
        elif sort == 'square_meters':
            listings = listings.order_by('-square_meters')
        else:
            listings = listings.order_by('-created_at')
        
        # Pagination
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        start = (page - 1) * page_size
        end = start + page_size
        
        # Get total count
        total_count = listings.count()
        
        # Execute query with optimizations and pagination
        listings = listings.select_related('user', 'property_type', 'availability').prefetch_related('images')[start:end]
        
        properties = []
        for listing in listings:
            properties.append(_build_property_data(listing, request, user_favorites))
        
        # Build pagination info
        next_page = page + 1 if end < total_count else None
        previous_page = page - 1 if page > 1 else None
        
        # Create query dict without page parameter to avoid duplication
        query_dict = request.GET.copy()
        query_dict.pop('page', None)
        query_string = query_dict.urlencode()
        
        # Build pagination URLs
        base_url = request.build_absolute_uri().split('?')[0]
        next_url = f"{base_url}?{query_string}&page={next_page}" if next_page else None
        previous_url = f"{base_url}?{query_string}&page={previous_page}" if previous_page else None
        
        return JsonResponse({
            'count': total_count,
            'next': next_url,
            'previous': previous_url,
            'results': properties
        })
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@optional_token_auth
def api_filter_options(request):
    """API endpoint for filter options (property types and availabilities)"""
    if request.method == 'GET':
        # These rarely change — ideal for caching
        data = cache.get(listing_filters_cache_key())
        if data is None:
            from apps.listings.models import PropertyType, Availability
            
            property_types = [
                {'id': pt.id, 'name': pt.name}
                for pt in PropertyType.objects.all()
            ]
            
            availabilities = [
                {'id': av.id, 'name': av.name, 'code': av.code}
                for av in Availability.objects.all().order_by('id')
            ]
            
            data = {
                'property_types': property_types,
                'availabilities': availabilities,
            }
            cache.set(listing_filters_cache_key(), data, CACHE_TTL_LONG)
        
        return JsonResponse(data)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@optional_token_auth
def api_recent_properties(request):
    """API endpoint for recent properties (efficient version)"""
    if request.method == 'GET':
        # Base recent listings are the same for everyone — cache them
        cache_key = 'api:recent_properties'
        properties = cache.get(cache_key)
        
        if properties is None:
            listings = Listing.objects.filter(
                is_public=True,
                is_active=True,
                is_featured=False
            ).select_related('user', 'property_type', 'availability').prefetch_related('images').order_by('-listed_date')[:5]
            
            properties = []
            for listing in listings:
                properties.append(_build_property_data(listing, request, {}))
            
            cache.set(cache_key, properties, CACHE_TTL_SHORT)
        
        return JsonResponse({'results': properties})
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@token_required
def api_favorite_properties(request):
    """API endpoint for favorite properties (mobile app)"""
    if request.method == 'GET':
        listings = Favorite.objects.filter(user=request.user).select_related(
            'listing__user',
            'listing__property_type',
            'listing__availability',
        ).prefetch_related('listing__images').filter(
            Q(listing__is_public=True) | Q(listing__user=request.user)
        ).order_by('-created_at')


        # Pre-fetch favorites to avoid N+1 queries
        user_favorites = {fav.listing_id: fav.notes for fav in listings}
        
        favorite_properties = []
        for favorite_listing in listings:
            favorite_properties.append(_build_property_data(favorite_listing.listing, request, user_favorites))

        return JsonResponse({'results': favorite_properties})

    return JsonResponse({'error': 'Method not allowed'}, status=405)

@token_required
def api_my_properties(request):
    """API endpoint for my properties (mobile app)"""
    if request.method == 'GET':
        listings = Listing.objects.filter(
            user=request.user
        ).select_related('user', 'property_type', 'availability').prefetch_related('images')
        
        # Pre-fetch user's favorites to avoid N+1 queries
        user_favorites = {
            fav.listing_id: fav.notes for fav in Favorite.objects.filter(user=request.user)
        }
        
        my_properties = []
        for listing in listings:
            my_properties.append(_build_property_data(listing, request, user_favorites))

        return JsonResponse({'results': my_properties})

    return JsonResponse({'error': 'Method not allowed'}, status=405)

@optional_token_auth
def api_listing_detail(request, property_id):
    """API endpoint for single property details (mobile app)"""
    if request.method == 'GET':
        
        try:
            # For anonymous users, cache the base property data
            cache_key = listing_detail_cache_key(property_id)
            property_data = None
            
            if not request.user.is_authenticated:
                property_data = cache.get(cache_key)
            
            if property_data is None:
                # Get the property
                listing = get_object_or_404(
                    Listing.objects.select_related('user', 'property_type', 'availability')
                    .prefetch_related('images'),
                    id=property_id,
                    is_active=True
                )

                # Check visibility: public OR (authenticated AND (owner OR superuser))
                if not listing.is_public:
                    if not request.user.is_authenticated or (listing.user != request.user and not request.user.is_superuser):
                        return JsonResponse({'error': 'Property not found or access denied'}, status=404)

                # Increment view count
                listing.view_count += 1
                listing.save(update_fields=['view_count'])

                property_data = _build_property_data(listing, request)
                
                # Cache for anonymous users only (no user-specific favorite data)
                if not request.user.is_authenticated and listing.is_public:
                    cache.set(cache_key, property_data, CACHE_TTL_MEDIUM)

            # Check if the property is favorited by the user (only if authenticated)
            is_favorited = False
            favorite_notes = ''
            if request.user.is_authenticated:
                # Need the actual listing object for favorite check
                listing = Listing.objects.filter(id=property_id, is_active=True).first()
                if listing:
                    favorite = Favorite.objects.filter(user=request.user, listing=listing).first()
                    is_favorited = favorite is not None
                    favorite_notes = favorite.notes if favorite else ''

            property_data['is_favorited'] = is_favorited
            property_data['favorite_notes'] = favorite_notes

            return JsonResponse(property_data)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    return JsonResponse({'error': 'Method not allowed'}, status=405)
