from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _
import re
from datetime import datetime


def validate_phone_number(value):
    """Validate phone number format"""
    pattern = r'^\+?1?\d{9,15}$'
    if not re.match(pattern, value):
        raise ValidationError(_('Please enter a valid phone number.'))
    return value


def validate_postal_code(value):
    """Validate postal code format"""
    pattern = r'^\d{5}(-\d{4})?$'
    if not re.match(pattern, value):
        raise ValidationError(_('Please enter a valid postal code.'))
    return value


def validate_year_built(value):
    """Validate year built is not in future"""
    current_year = datetime.now().year
    if value > current_year:
        raise ValidationError(_('Year built cannot be in the future.'))
    if value < 1800:
        raise ValidationError(_('Year built seems too old.'))
    return value


def validate_square_meters(value):
    """Validate square meters is reasonable"""
    if value <= 0:
        raise ValidationError(_('Square meters must be greater than 0.'))
    if value > 10000:
        raise ValidationError(_('Square meters seems too large.'))
    return value


def validate_price(value):
    """Validate price is reasonable"""
    if value <= 0:
        raise ValidationError(_('Price must be greater than 0.'))
    if value > 100000000:  # 100 million
        raise ValidationError(_('Price seems too high.'))
    return value


def validate_license_number(value):
    """Validate real estate license number format"""
    if not value:
        return value
    
    # Basic validation - adjust based on your state's requirements
    pattern = r'^[A-Z0-9]{6,20}$'
    if not re.match(pattern, value.upper()):
        raise ValidationError(_('Please enter a valid license number.'))
    return value


def validate_website_url(value):
    """Validate website URL"""
    if not value:
        return value
    
    if not (value.startswith('http://') or value.startswith('https://')):
        raise ValidationError(_('Website URL must start with http:// or https://'))
    return value


def validate_bio_length(value):
    """Validate bio length"""
    if len(value) > 1000:
        raise ValidationError(_('Bio cannot be longer than 1000 characters.'))
    return value


def validate_message_content(value):
    """Validate message content"""
    if len(value.strip()) < 10:
        raise ValidationError(_('Message must be at least 10 characters long.'))
    if len(value) > 5000:
        raise ValidationError(_('Message cannot be longer than 5000 characters.'))
    return value


def validate_rating(value):
    """Validate rating is between 1 and 5"""
    if not 1 <= value <= 5:
        raise ValidationError(_('Rating must be between 1 and 5.'))
    return value


def validate_search_params(value):
    """Validate search parameters JSON"""
    if not isinstance(value, dict):
        raise ValidationError(_('Search parameters must be a valid JSON object.'))
    
    # Validate specific search parameters
    allowed_keys = ['property_type', 'min_price', 'max_price', 'min_sale_price', 'max_sale_price', 
                   'min_rent_price', 'max_rent_price', 'bedrooms', 'bathrooms', 
                   'location', 'city', 'state', 'zip_code', 'featured', 'pet_friendly', 'user']
    
    for key in value.keys():
        if key not in allowed_keys:
            raise ValidationError(_(f'Invalid search parameter: {key}'))
    
    return value


def validate_service_areas(value):
    """Validate service areas list"""
    if not isinstance(value, list):
        raise ValidationError(_('Service areas must be a list.'))
    
    if len(value) > 50:
        raise ValidationError(_('Cannot have more than 50 service areas.'))
    
    for area in value:
        if not isinstance(area, str) or len(area.strip()) < 2:
            raise ValidationError(_('Each service area must be a string with at least 2 characters.'))
    
    return value


def validate_social_links(value):
    """Validate social media links"""
    if not isinstance(value, dict):
        raise ValidationError(_('Social links must be a dictionary.'))
    
    allowed_platforms = ['facebook', 'twitter', 'instagram', 'linkedin', 'youtube']
    
    for platform, url in value.items():
        if platform not in allowed_platforms:
            raise ValidationError(_(f'Unsupported platform: {platform}'))
        
        if url and not (url.startswith('http://') or url.startswith('https://')):
            raise ValidationError(_(f'Invalid URL for {platform}. URL must start with http:// or https://'))
    
    return value


def validate_coordinates(value):
    """Validate latitude and longitude coordinates"""
    if not isinstance(value, dict):
        raise ValidationError(_('Coordinates must be a dictionary with latitude and longitude.'))
    
    if 'latitude' not in value or 'longitude' not in value:
        raise ValidationError(_('Coordinates must include both latitude and longitude.'))
    
    lat = value['latitude']
    lon = value['longitude']
    
    if not (-90 <= lat <= 90):
        raise ValidationError(_('Latitude must be between -90 and 90.'))
    
    if not (-180 <= lon <= 180):
        raise ValidationError(_('Longitude must be between -180 and 180.'))
    
    return value


def validate_image_size(value):
    """Validate image file size"""
    max_size = 5 * 1024 * 1024  # 5MB
    
    if value.size > max_size:
        raise ValidationError(_('Image size cannot be larger than 5MB.'))
    
    return value


def validate_image_format(value):
    """Validate image file format"""
    allowed_formats = ['JPEG', 'PNG', 'WEBP']
    
    if value.image.format not in allowed_formats:
        raise ValidationError(_('Image must be in JPEG, PNG, or WEBP format.'))
    
    return value


# Custom validator classes
class PhoneValidator(RegexValidator):
    regex = r'^\+?1?\d{9,15}$'
    message = _('Please enter a valid phone number.')


class PostalCodeValidator(RegexValidator):
    regex = r'^\d{5}(-\d{4})?$'
    message = _('Please enter a valid postal code.')


class LicenseNumberValidator(RegexValidator):
    regex = r'^[A-Z0-9]{6,20}$'
    message = _('Please enter a valid license number.')


def validate_listing_title(value):
    """Validate listing title"""
    if len(value.strip()) < 10:
        raise ValidationError(_('Listing title must be at least 10 characters long.'))
    if len(value) > 255:
        raise ValidationError(_('Listing title cannot be longer than 255 characters.'))
    return value


def validate_listing_description(value):
    """Validate listing description"""
    if len(value.strip()) < 50:
        raise ValidationError(_('Listing description must be at least 50 characters long.'))
    if len(value) > 10000:
        raise ValidationError(_('Listing description cannot be longer than 10,000 characters.'))
    return value


def validate_agent_specialties(value):
    """Validate agent specialties"""
    if not value:
        return value
    
    specialties = [s.strip() for s in value.split(',')]
    
    if len(specialties) > 10:
        raise ValidationError(_('Cannot have more than 10 specialties.'))
    
    for specialty in specialties:
        if len(specialty) < 2:
            raise ValidationError(_('Each specialty must be at least 2 characters long.'))
    
    return value


def validate_languages(value):
    """Validate languages spoken"""
    if not value:
        return value
    
    languages = [l.strip() for l in value.split(',')]
    
    if len(languages) > 10:
        raise ValidationError(_('Cannot list more than 10 languages.'))
    
    return value
