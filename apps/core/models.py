from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.urls import reverse
from imagekit.models import ImageSpecField
from imagekit.processors import ResizeToFit, ResizeToFill, SmartResize


class PropertyType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    icon = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = _('Property Type')
        verbose_name_plural = _('Property Types')

    def __str__(self):
        return self.name


class Availability(models.Model):
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=50, unique=True)
    color = models.CharField(max_length=7, default='#007bff')  # Hex color

    class Meta:
        verbose_name = _('Availability')
        verbose_name_plural = _('Availabilities')

    def __str__(self):
        return self.name


class Listing(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(null=True, blank=True)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    rental_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    minimum_lease_months = models.PositiveIntegerField(null=True, blank=True, help_text="Minimum lease months for rental properties")
    property_type = models.ForeignKey(PropertyType, on_delete=models.SET_NULL, null=True)
    availability = models.ForeignKey(Availability, on_delete=models.SET_NULL, null=True, blank=True, related_name='listings_primary')
    bedrooms = models.PositiveIntegerField(null=True, blank=True)
    bathrooms = models.PositiveIntegerField(null=True, blank=True)
    square_meters = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    state = models.CharField(max_length=100, null=True, blank=True)
    postal_code = models.CharField(max_length=20, null=True, blank=True)
    country = models.CharField(max_length=100, default='Thailand', null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_public = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    year_built = models.PositiveIntegerField(null=True, blank=True)
    parking_spaces = models.PositiveIntegerField(null=True, blank=True, default=0)
    garage = models.BooleanField(default=False)
    pool = models.BooleanField(default=False)
    garden = models.BooleanField(default=False)
    furnished = models.BooleanField(default=False)
    pet_friendly = models.BooleanField(default=False)

    listed_date = models.DateTimeField(default=timezone.now)
    view_count = models.PositiveIntegerField(default=0)
    contact_count = models.PositiveIntegerField(default=0)
    search_text = models.TextField(null=True, blank=True, help_text="Full-text search index field")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='listings')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Listing')
        verbose_name_plural = _('Listings')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['city']),
            models.Index(fields=['property_type']),
            models.Index(fields=['is_public', 'is_active']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['sale_price']),
            models.Index(fields=['rental_price']),
            models.Index(fields=['is_public', 'is_active', '-created_at'], name='listing_public_active_created'),
            models.Index(fields=['city', 'property_type'], name='listing_city_type'),
        ]

    def get_absolute_url(self):
        return reverse('listings:detail', kwargs={'slug': self.slug})

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        from django.utils.text import slugify
        import uuid
        
        # Generate slug if it doesn't exist
        if not self.slug:
            self.slug = slugify(self.title[:30]) + '-' + str(uuid.uuid4())[:8]
        else:
            # If slug is provided/edited, ensure it's unique
            original_slug = self.slug
            slug = slugify(original_slug)
            
            # If slugify changed the original, use the slugified version
            if slug != original_slug:
                self.slug = slug
            
            # Check for uniqueness and append suffix if needed
            if not self._state.adding:  # This is an update
                original_obj = Listing.objects.get(pk=self.pk)
                # If slug hasn't changed, no need to check uniqueness
                if original_obj.slug == self.slug:
                    super().save(*args, **kwargs)
                    return
            
            # Ensure slug is unique
            unique_slug = self.slug
            counter = 1
            while Listing.objects.filter(slug=unique_slug).exclude(pk=self.pk if not self._state.adding else None).exists():
                unique_slug = f"{self.slug}-{counter}"
                counter += 1
            
            self.slug = unique_slug
        
        # Update search_text field for full-text search
        self.search_text = f"{self.title} {self.description or ''} {self.address or ''} {self.city or ''}"
        
        super().save(*args, **kwargs)


class ListingImage(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='images')
    image_file = models.ImageField(upload_to='listing_images/')
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    # ImageKit specs for different sizes
    thumbnail = ImageSpecField(
        source='image_file',
        processors=[ResizeToFill(300, 225)],
        format='JPEG',
        options={'quality': 85}
    )
    
    medium = ImageSpecField(
        source='image_file',
        processors=[ResizeToFit(800, 600)],
        format='JPEG',
        options={'quality': 85}
    )
    
    large = ImageSpecField(
        source='image_file',
        processors=[ResizeToFit(1600, 1200)],
        format='JPEG',
        options={'quality': 85}
    )
    
    # WebP variants
    thumbnail_webp = ImageSpecField(
        source='image_file',
        processors=[ResizeToFill(300, 225)],
        format='WEBP',
        options={'quality': 85}
    )
    
    medium_webp = ImageSpecField(
        source='image_file',
        processors=[ResizeToFit(800, 600)],
        format='WEBP',
        options={'quality': 85}
    )
    
    large_webp = ImageSpecField(
        source='image_file',
        processors=[ResizeToFit(1600, 1200)],
        format='WEBP',
        options={'quality': 85}
    )

    class Meta:
        verbose_name = _('Listing Image')
        verbose_name_plural = _('Listing Images')
        ordering = ['order']

    def __str__(self):
        return f"{self.listing.title} - Listing Image {self.order}"


class PropertyFeature(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='propertyfeature_set', null=True)
    feature = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, blank=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = _('Property Feature')
        verbose_name_plural = _('Property Features')
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"{self.listing.title} - {self.feature}"
