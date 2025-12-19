from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.core.exceptions import ValidationError
from urllib.parse import urlencode


class SavedSearch(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    search_params = models.JSONField()
    email_alerts = models.BooleanField(default=False)
    last_alert_sent = models.DateTimeField(null=True, blank=True, help_text="Last time an email alert was sent for this search")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Saved Search')
        verbose_name_plural = _('Saved Searches')
        indexes = [
            models.Index(fields=['user', 'email_alerts']),
            models.Index(fields=['last_alert_sent']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.name}"
    
    def clean(self):
        """Validate the saved search data"""
        if self.name and not self.name.strip():
            raise ValidationError({'name': _('Search name cannot be empty or contain only whitespace.')})
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
    
    def get_search_url(self):
        """Generate search URL from saved parameters"""
        from django.urls import reverse
        search_url = reverse('search:search')
        
        if self.search_params:
            # Extract actual search_params from the saved data structure
            # The data is saved as: {name: '', email_alerts: false, search_params: {...}}
            params = self.search_params.get('search_params', {}) if isinstance(self.search_params, dict) else {}
            
            # Build query parameters
            query_params = {}
            for key, value in params.items():
                if isinstance(value, list):
                    if value:  # Only include if list is not empty
                        query_params[key] = value
                elif value is not None and value != '':  # Only include if value is not None or empty string
                    query_params[key] = value
            
            if query_params:
                query_string = urlencode(query_params, doseq=True)
                search_url += f"?{query_string}"
        
        return search_url


class SearchHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    search_params = models.JSONField()
    ip_address = models.GenericIPAddressField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Search History')
        verbose_name_plural = _('Search Histories')
        ordering = ['-created_at']

    def __str__(self):
        return f"Search by {self.user.email if self.user else 'Anonymous'}"
    
    def get_search_url(self):
        """Generate search URL from search parameters"""
        from django.urls import reverse
        search_url = reverse('search:search')
        if self.search_params:
            # Flatten list parameters for URL
            params = {}
            for key, value in self.search_params.items():
                if isinstance(value, list):
                    if value:  # Only include if list is not empty
                        params[key] = value
                elif value is not None:  # Only include if value is not None
                    params[key] = value
            if params:
                query_string = urlencode(params, doseq=True)
                search_url += f"?{query_string}"
        return search_url
    
    def get_display_name(self):
        """Generate a human-readable name for the search"""
        if not self.search_params:
            return "All Properties"
        
        parts = []
        
        # Location
        location = self.search_params.get('search') or self.search_params.get('location') or self.search_params.get('keywords')
        if location:
            # Handle if location is a list
            if isinstance(location, list):
                if location:  # If list is not empty
                    location_str = str(location[0])
                    if location_str.strip():  # Check if not just whitespace
                        parts.append(f"Location: {location_str.strip()}")
            else:
                # Handle if location is a string
                if location.strip():  # Check if not just whitespace
                    parts.append(f"Location: {location.strip()}")
        
        # Property type
        property_types = self.search_params.get('property_type')
        if property_types:
            if isinstance(property_types, list):
                if len(property_types) == 1:
                    parts.append(f"Type: {property_types[0]}")
                else:
                    parts.append(f"Types: {', '.join(property_types[:2])}")
            else:
                parts.append(f"Type: {property_types}")
        
        # Price range
        min_price = self.search_params.get('min_sale_price') or self.search_params.get('min_rent_price') or self.search_params.get('min_price')
        max_price = self.search_params.get('max_sale_price') or self.search_params.get('max_rent_price') or self.search_params.get('max_price')
        if min_price or max_price:
            if min_price and max_price:
                parts.append(f"Price: ฿{min_price} - ฿{max_price}")
            elif min_price:
                parts.append(f"From: ฿{min_price}")
            else:
                parts.append(f"To: ฿{max_price}")
        
        # Bedrooms
        bedrooms = self.search_params.get('bedrooms')
        if bedrooms:
            parts.append(f"{bedrooms}+ beds")
        
        # Availability
        availability = self.search_params.get('availability')
        if availability:
            if isinstance(availability, list):
                if len(availability) == 1:
                    parts.append(f"Status: {'For Sale' if availability[0] == '1' else 'For Rent' if availability[0] == '2' else availability[0]}")
                else:
                    parts.append("Multiple statuses")
        
        # If no specific filters, use search keywords
        if not parts and location:
            return f"Search: {location.strip()}" if location.strip() else "All Properties"
        elif not parts:
            return "All Properties"
        
        return " | ".join(parts[:3])  # Limit to 3 parts
