from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.urls import reverse
from imagekit.models import ImageSpecField
from imagekit.processors import ResizeToFit, ResizeToFill, SmartResize
from apps.core.image_processors import AddWatermark
from utils.validators import validate_image_size, validate_image_format


class PropertyType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    icon = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = _('Property Type')
        verbose_name_plural = _('Property Types')
        db_table = 'core_propertytype'

    def __str__(self):
        return self.name


class Availability(models.Model):
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=50, unique=True)
    color = models.CharField(max_length=7, default='#007bff')  # Hex color

    class Meta:
        verbose_name = _('Availability')
        verbose_name_plural = _('Availabilities')
        db_table = 'core_availability'

    def __str__(self):
        return self.name


class ListingManager(models.Manager):
    def active(self):
        """Return active and public listings"""
        return self.filter(is_active=True, is_public=True)
    
    def featured(self):
        """Return featured listings"""
        return self.filter(is_featured=True, is_active=True, is_public=True)


class Listing(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(null=True, blank=True)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    rent_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    minimum_lease_months = models.PositiveIntegerField(null=True, blank=True, help_text=_("Minimum lease months for rental properties"))
    property_type = models.ForeignKey(PropertyType, on_delete=models.SET_NULL, null=True)
    availability = models.ForeignKey(Availability, on_delete=models.SET_NULL, null=True, blank=True, related_name='listings_primary')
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

    square_meters = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    bedrooms = models.PositiveIntegerField(null=True, blank=True)
    bathrooms = models.PositiveIntegerField(null=True, blank=True)
    furnished = models.BooleanField(default=False)
    pet_friendly = models.BooleanField(default=False)

    listed_date = models.DateTimeField(default=timezone.now)
    view_count = models.PositiveIntegerField(default=0)
    contact_count = models.PositiveIntegerField(default=0)
    search_text = models.TextField(null=True, blank=True, help_text="Full-text search index field")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='listings')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = ListingManager()

    class Meta:
        verbose_name = _('Listing')
        verbose_name_plural = _('Listings')
        ordering = ['-created_at']
        db_table = 'core_listing'
        indexes = [
            models.Index(fields=['city']),
            models.Index(fields=['property_type']),
            models.Index(fields=['is_public', 'is_active']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['sale_price']),
            models.Index(fields=['rent_price']),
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
                # If slug hasn't changed, no need to check uniqueness
                # Use only the slug field to avoid a full SELECT
                current_slug = Listing.objects.filter(pk=self.pk).values_list('slug', flat=True).first()
                if current_slug == self.slug:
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

        if self.sale_price is not None and self.sale_price < 0:
            raise ValidationError("Sale price cannot be negative")
        if self.rent_price is not None and self.rent_price < 0:
            raise ValidationError("Rental price cannot be negative")

        if self.square_meters is not None and self.square_meters < 0:
            raise ValidationError("Square meters cannot be negative")

        super().save(*args, **kwargs)
    
    def get_primary_image(self):
        """Get the primary image for this listing, or first image if no primary.
        Uses prefetched data when available to avoid N+1 queries."""
        # Use prefetched images if available (avoids extra query)
        if hasattr(self, '_prefetched_objects_cache') and 'images' in self._prefetched_objects_cache:
            images = list(self._prefetched_objects_cache['images'])
            for img in images:
                if img.is_primary:
                    return img
            return images[0] if images else None

        primary = self.images.filter(is_primary=True).first()
        if primary:
            return primary
        # Return first image if no primary is set
        return self.images.order_by('order').first()
    
    def get_price_display(self):
        """Return formatted price based on listing type"""
        from django.contrib.humanize.templatetags.humanize import intcomma
        
        if self.sale_price is not None:
            return f"${intcomma(int(self.sale_price))}"
        elif self.rent_price is not None:
            return f"${intcomma(int(self.rent_price))}/month"
        return "Price on request"
    
    def is_favorited_by_user(self, user):
        """Check if this listing is favorited by the given user"""
        if not user.is_authenticated:
            return False
        return self.favorite_set.filter(user=user).exists()


class ListingImageManager(models.Manager):
    def primary(self):
        return self.filter(is_primary=True)


class ListingImage(models.Model):
    PROCESSING_PENDING = 'pending'
    PROCESSING_COMPLETE = 'complete'
    PROCESSING_ERROR = 'error'
    
    PROCESSING_STATUS_CHOICES = [
        (PROCESSING_PENDING, 'Pending'),
        (PROCESSING_COMPLETE, 'Complete'),
        (PROCESSING_ERROR, 'Error'),
    ]
    
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='images')
    image_file = models.ImageField(
        upload_to='listing_images/',
        validators=[
            validate_image_size,
            validate_image_format,
        ],
    )
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    processing_status = models.CharField(
        max_length=20,
        choices=PROCESSING_STATUS_CHOICES,
        default=PROCESSING_PENDING
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    objects = ListingImageManager()

    # ImageKit specs for different sizes with watermark
    thumbnail = ImageSpecField(
        source='image_file',
        processors=[
            ResizeToFill(300, 225),
            AddWatermark(opacity=0.7)
        ],
        format='JPEG',
        options={'quality': 85}
    )
    
    medium = ImageSpecField(
        source='image_file',
        processors=[
            ResizeToFit(800, 600),
            AddWatermark(opacity=0.7)
        ],
        format='JPEG',
        options={'quality': 85}
    )
    
    large = ImageSpecField(
        source='image_file',
        processors=[
            ResizeToFit(1600, 1200),
            AddWatermark(opacity=0.7)
        ],
        format='JPEG',
        options={'quality': 85}
    )
    
    # WebP variants with watermark
    thumbnail_webp = ImageSpecField(
        source='image_file',
        processors=[
            ResizeToFill(300, 225),
            AddWatermark(opacity=0.7)
        ],
        format='WEBP',
        options={'quality': 85}
    )
    
    medium_webp = ImageSpecField(
        source='image_file',
        processors=[
            ResizeToFit(800, 600),
            AddWatermark(opacity=0.7)
        ],
        format='WEBP',
        options={'quality': 85}
    )
    
    large_webp = ImageSpecField(
        source='image_file',
        processors=[
            ResizeToFit(1600, 1200),
            AddWatermark(opacity=0.7)
        ],
        format='WEBP',
        options={'quality': 85}
    )

    class Meta:
        verbose_name = _('Listing Image')
        verbose_name_plural = _('Listing Images')
        ordering = ['order']
        db_table = 'core_listingimage'

    def __str__(self):
        return f"{self.listing.title} - Listing Image {self.order}"
    
    def save(self, *args, **kwargs):
        # Check if this is an update of processing_status only
        update_fields = kwargs.get('update_fields')
        if update_fields and update_fields == ['processing_status']:
            # Skip triggering processing when only updating status
            super().save(*args, **kwargs)
            return
            
        # Set status to pending when image file is changed
        if self.pk:
            # Avoid a full SELECT by comparing only the image_file path
            current_file = ListingImage.objects.filter(pk=self.pk).values_list('image_file', flat=True).first()
            if current_file != self.image_file:
                self.processing_status = self.PROCESSING_PENDING
        else:
            self.processing_status = self.PROCESSING_PENDING
        
        super().save(*args, **kwargs)
        
        # Trigger async processing if image exists and not already processing
        if self.image_file and self.processing_status == self.PROCESSING_PENDING:
            from apps.core.tasks import process_listing_image
            process_listing_image.delay(self.pk)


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
        db_table = 'core_propertyfeature'

    def __str__(self):
        return f"{self.listing.title} - {self.feature}"
