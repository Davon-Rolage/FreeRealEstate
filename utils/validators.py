from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _
import re
from datetime import datetime
import logging
import os

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Virus scanning via ClamAV
# ---------------------------------------------------------------------------

def get_clamav_client():
    """
    Return a ClamAV client if available, otherwise None.
    Tries Unix socket first, then TCP on localhost:3310.
    """
    try:
        import clamd
    except ImportError:
        return None

    # Try Unix socket (common on Linux/macOS)
    try:
        client = clamd.ClamdUnixSocket()
        client.ping()
        return client
    except Exception:
        pass

    # Try TCP (common in Docker / CI)
    try:
        client = clamd.ClamdNetworkSocket()
        client.ping()
        return client
    except Exception:
        pass

    return None


def scan_file_for_viruses(file_obj):
    """
    Scan a file-like object with ClamAV.

    Raises ValidationError if a virus is found.
    Logs a warning and skips scanning if ClamAV is not available.
    """
    client = get_clamav_client()
    if client is None:
        logger.warning(
            "ClamAV not available — file upload accepted without virus scan. "
            "Install and start clamd to enable scanning."
        )
        return

    # Ensure we're at the start of the file
    if hasattr(file_obj, 'seek'):
        file_obj.seek(0)

    try:
        result = client.scan_stream(file_obj.read())
    except Exception as exc:
        logger.error("ClamAV scan failed: %s", exc)
        raise ValidationError(
            _('Virus scanner unavailable. Please try again later.')
        )

    # result is either None (clean) or a dict like {'stream': ('FOUND', 'Eicar-Test-Signature')}
    if result:
        for key, status in result.items():
            if isinstance(status, tuple) and status[0] == 'FOUND':
                virus_name = status[1]
                logger.warning("Virus found in upload: %s", virus_name)
                raise ValidationError(
                    _('File appears to be infected with malware (%(virus)s) and cannot be uploaded.') % {'virus': virus_name}
                )


# ---------------------------------------------------------------------------
# Image / file upload validators
# ---------------------------------------------------------------------------

ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']
ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp']
ALLOWED_IMAGE_FORMATS = ['JPEG', 'PNG', 'WEBP']
MAX_IMAGE_SIZE = 6 * 1024 * 1024  # 6MB
MAX_DOCUMENT_SIZE = 10 * 1024 * 1024  # 10MB


def _validate_upload_common(file_obj, max_size, allowed_types=None, allowed_extensions=None):
    """
    Common validation logic used by both model and view-level validators.

    - Size check
    - Content-type check (if allowed_types provided)
    - Extension check (if allowed_extensions provided)
    - Virus scan
    """
    if not file_obj:
        return

    # Size
    if hasattr(file_obj, 'size') and file_obj.size > max_size:
        raise ValidationError(
            _('File size cannot exceed %(size)s MB.') % {'size': max_size // (1024 * 1024)}
        )

    # Content-type
    if allowed_types:
        content_type = getattr(file_obj, 'content_type', None)
        if content_type and content_type not in allowed_types:
            raise ValidationError(
                _('File type not allowed. Allowed types: %(types)s') % {
                    'types': ', '.join(allowed_types)
                }
            )

    # Extension
    if allowed_extensions:
        name = getattr(file_obj, 'name', '')
        ext = os.path.splitext(name)[1].lower()
        if ext not in allowed_extensions:
            raise ValidationError(
                _('File extension not allowed. Allowed: %(exts)s') % {
                    'exts': ', '.join(allowed_extensions)
                }
            )

    # Virus scan
    scan_file_for_viruses(file_obj)


def validate_image_upload(file_obj):
    """
    Validate an image upload at view/form level.

    Checks:
    - Max 6MB
    - JPEG, PNG, or WEBP only
    - Virus scan via ClamAV
    """
    _validate_upload_common(
        file_obj,
        max_size=MAX_IMAGE_SIZE,
        allowed_types=ALLOWED_IMAGE_TYPES,
        allowed_extensions=ALLOWED_IMAGE_EXTENSIONS,
    )


def validate_document_upload(file_obj):
    """
    Validate a document upload at view/form level.

    Checks:
    - Max 10MB
    - Virus scan via ClamAV
    """
    _validate_upload_common(
        file_obj,
        max_size=MAX_DOCUMENT_SIZE,
    )


# ---------------------------------------------------------------------------
# Django model-field validators (defence in depth)
# ---------------------------------------------------------------------------

def validate_image_size(value):
    """Validate image file size (model-level)."""
    max_size = MAX_IMAGE_SIZE
    if value.size > max_size:
        raise ValidationError(_('Image size cannot be larger than %(size)s MB.') % {'size': max_size // (1024 * 1024)})
    return value


def validate_image_format(value):
    """Validate image file format (model-level)."""
    if value.image.format not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError(
            _('Image must be in %(formats)s format.') % {'formats': ', '.join(ALLOWED_IMAGE_FORMATS)}
        )
    return value


# ---------------------------------------------------------------------------
# Legacy / existing validators
# ---------------------------------------------------------------------------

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
