from django import forms
from django.utils.translation import gettext_lazy as _
from apps.core.models import Listing, PropertyType, Availability, PropertyFeature


class PropertyFeatureForm(forms.ModelForm):
    """Form for property features"""
    class Meta:
        model = PropertyFeature
        fields = ['feature', 'icon']
        widgets = {
            'feature': forms.TextInput(attrs={
                'placeholder': _('e.g., Swimming Pool, Air Conditioning')
            }),
            'icon': forms.TextInput(attrs={
                'placeholder': _('e.g., bi-water, bi-wind')
            })
        }


class ListingForm(forms.ModelForm):
    """Form for creating and editing property listings"""
    
    class Meta:
        model = Listing
        fields = [
            'title', 'slug', 'description', 'property_type', 'availability',
            'sale_price', 'rental_price', 'minimum_lease_months', 'bedrooms', 'bathrooms',
            'square_meters', 'year_built', 'parking_spaces',
            'furnished', 'pet_friendly', 'is_featured', 'is_public',
            'address', 'city', 'state', 'postal_code', 'country'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': _('Enter property title'),
                'class': 'form-control'
            }),
            'slug': forms.TextInput(attrs={
                'placeholder': _('URL-friendly version of title'),
                'class': 'form-control'
            }),
            'description': forms.Textarea(attrs={
                'rows': 13,
                'placeholder': _('Describe your property...'),
                'class': 'form-control'
            }),
            'sale_price': forms.NumberInput(attrs={
                'placeholder': '0.00',
                'step': '0.01',
                'class': 'form-control'
            }),
            'rental_price': forms.NumberInput(attrs={
                'placeholder': '0.00',
                'step': '0.01',
                'class': 'form-control'
            }),
            'minimum_lease_months': forms.NumberInput(attrs={
                'min': '1',
                'max': '120',
                'placeholder': '0',
                'class': 'form-control'
            }),
            'bedrooms': forms.NumberInput(attrs={
                'min': '0',
                'placeholder': '0',
                'class': 'form-control'
            }),
            'bathrooms': forms.NumberInput(attrs={
                'min': '0',
                'placeholder': '0',
                'class': 'form-control'
            }),
            'square_meters': forms.NumberInput(attrs={
                'step': '0.01',
                'placeholder': '0.00',
                'class': 'form-control'
            }),
            'year_built': forms.NumberInput(attrs={
                'min': '1800',
                'max': '2030',
                'placeholder': '2025',
                'class': 'form-control'
            }),
            'parking_spaces': forms.NumberInput(attrs={
                'min': '0',
                'placeholder': '0',
                'class': 'form-control'
            }),
            'address': forms.TextInput(attrs={
                'placeholder': _('Enter street address'),
                'class': 'form-control'
            }),
            'city': forms.TextInput(attrs={
                'placeholder': _('Enter city'),
                'class': 'form-control'
            }),
            'state': forms.TextInput(attrs={
                'placeholder': _('Enter state/province'),
                'class': 'form-control'
            }),
            'postal_code': forms.TextInput(attrs={
                'placeholder': _('Enter postal code'),
                'class': 'form-control'
            }),
            'country': forms.TextInput(attrs={
                'placeholder': _('Enter country'),
            }),
            'property_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'availability': forms.Select(attrs={
                'class': 'form-select'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Add placeholders and labels
        self.fields['title'].label = _('Property Title')
        self.fields['slug'].label = _('URL Slug')
        self.fields['description'].label = _('Description')
        self.fields['property_type'].label = _('Property Type')
        self.fields['availability'].label = _('Availability')
        self.fields['sale_price'].label = _('Sale Price (฿)')
        self.fields['rental_price'].label = _('Monthly Rent (฿)')
        self.fields['minimum_lease_months'].label = _('Minimum Lease Months')
        self.fields['bedrooms'].label = _('Bedrooms')
        self.fields['bathrooms'].label = _('Bathrooms')
        self.fields['square_meters'].label = _('Square Meters')
        self.fields['year_built'].label = _('Year Built')
        self.fields['parking_spaces'].label = _('Parking Spaces')
        self.fields['furnished'].label = _('Furnished')
        self.fields['pet_friendly'].label = _('Pet Friendly')
        self.fields['is_featured'].label = _('Featured Listing')
        self.fields['is_public'].label = _('Show on website')
        self.fields['address'].label = _('Street Address')
        self.fields['city'].label = _('City')
        self.fields['state'].label = _('State/Province')
        self.fields['postal_code'].label = _('Postal Code')
        self.fields['country'].label = _('Country')
        
        # Make price fields optional
        self.fields['sale_price'].required = False
        self.fields['rental_price'].required = False
        self.fields['bedrooms'].required = False
        self.fields['bathrooms'].required = False
        self.fields['square_meters'].required = False
        self.fields['year_built'].required = False
        
        # Add help text
        self.fields['sale_price'].help_text = _('Leave blank if for rent only')
        self.fields['rental_price'].help_text = _('Leave blank if for sale only')
        self.fields['year_built'].help_text = _('Year the property was built')
        self.fields['is_public'].help_text = _('Visible to others on the website')
        self.fields['slug'].help_text = _('URL-friendly version. Will be auto-generated from title if left blank. Unique suffix will be added if needed.')
        
        # Filter property types and availabilities to only active ones
        self.fields['property_type'].queryset = PropertyType.objects.all()
        self.fields['availability'].queryset = Availability.objects.all()
    
    def clean(self):
        cleaned_data = super().clean()
        sale_price = cleaned_data.get('sale_price')
        rental_price = cleaned_data.get('rental_price')
        
        # At least one price should be set
        if not sale_price and not rental_price:
            raise forms.ValidationError(
                _('Please set either a sale price or rental price.')
            )
        
        return cleaned_data
    
    def clean_sale_price(self):
        sale_price = self.cleaned_data.get('sale_price')
        if sale_price and sale_price <= 0:
            raise forms.ValidationError(_('Sale price must be greater than 0.'))
        return sale_price
    
    def clean_rental_price(self):
        rental_price = self.cleaned_data.get('rental_price')
        if rental_price and rental_price <= 0:
            raise forms.ValidationError(_('Rental price must be greater than 0.'))
        return rental_price
    
    def clean_slug(self):
        slug = self.cleaned_data.get('slug')
        if slug:
            from django.utils.text import slugify
            # Ensure slug is properly formatted
            slug = slugify(slug)
            if not slug:
                raise forms.ValidationError(_('Slug cannot be empty or contain only special characters.'))
            
            # Check for uniqueness (excluding current instance if editing)
            queryset = Listing.objects.filter(slug=slug)
            if self.instance and self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)
            
            if queryset.exists():
                raise forms.ValidationError(_('Listing with this Slug already exists.'))
            
            self.cleaned_data['slug'] = slug
        
        return slug
