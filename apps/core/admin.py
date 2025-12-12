from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Count
from .models import PropertyType, Availability, Listing, ListingImage, PropertyFeature


@admin.register(PropertyType)
class PropertyTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon', 'listing_count']
    search_fields = ['name']
    ordering = ['name']
    
    def listing_count(self, obj):
        count = obj.listing_set.count()
        return format_html('<span style="color: blue;">{}</span>', count)
    listing_count.short_description = 'Listings'


@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'code', 'color']
    search_fields = ['name']
    ordering = ['name']


class ImageInline(admin.TabularInline):
    model = ListingImage
    extra = 3
    fields = ['image_file', 'caption', 'is_primary', 'order']
    readonly_fields = ['image_preview']
    
    def image_preview(self, obj):
        if obj.image_file:
            return format_html('<img src="{}" width="100" height="75" style="object-fit: cover;" />', obj.image_file.url)
        return "No listing image"
    image_preview.short_description = 'Preview'


class PropertyFeatureInline(admin.TabularInline):
    model = PropertyFeature
    extra = 5
    fields = ['feature', 'icon']


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'property_type', 'availability', 'city', 'state', 
        'sale_price', 'rental_price', 'bedrooms', 'bathrooms', 
        'is_public', 'is_featured', 'is_active', 'created_at'
    ]
    list_filter = [
        'property_type', 'availability', 'is_public', 'is_featured', 
        'is_active', 'city', 'state', 'bedrooms', 'bathrooms',
        'garage', 'pool', 'garden', 'furnished', 'pet_friendly'
    ]
    search_fields = ['title', 'description', 'address', 'city', 'state']
    list_editable = ['is_public', 'is_featured', 'is_active']
    readonly_fields = ['view_count', 'contact_count', 'created_at', 'updated_at']
    inlines = [ImageInline, PropertyFeatureInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'description', 'user', 'property_type', 'availability')
        }),
        ('Pricing', {
            'fields': ('sale_price', 'rental_price')
        }),
        ('Property Details', {
            'fields': ('bedrooms', 'bathrooms', 'square_meters', 'year_built', 'parking_spaces')
        }),
        ('Features', {
            'fields': ('garage', 'pool', 'garden', 'furnished', 'pet_friendly')
        }),
        ('Location', {
            'fields': ('address', 'city', 'state', 'postal_code', 'country', 'latitude', 'longitude')
        }),
        ('Status', {
            'fields': ('is_public', 'is_featured', 'is_active', 'listed_date')
        }),
        ('Statistics', {
            'fields': ('view_count', 'contact_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('property_type', 'availability', 'user')


@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ['listing', 'caption', 'is_primary', 'order', 'image_preview']
    list_filter = ['is_primary', 'listing__property_type']
    search_fields = ['listing__title', 'caption']
    list_editable = ['is_primary', 'order']
    readonly_fields = ['image_preview']
    
    def image_preview(self, obj):
        if obj.image_file:
            return format_html('<img src="{}" width="100" height="75" style="object-fit: cover;" />', obj.image_file.url)
        return "No image"
    image_preview.short_description = 'Preview'


@admin.register(PropertyFeature)
class PropertyFeatureAdmin(admin.ModelAdmin):
    list_display = ['listing', 'feature', 'icon', 'created_at']
    list_filter = ['feature', 'listing__property_type']
    search_fields = ['feature', 'listing__title']
    list_editable = ['icon']
