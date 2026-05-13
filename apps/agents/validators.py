"""
Custom validators for agent app
"""
from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions
from django.utils.translation import gettext_lazy as _
from django.conf import settings
import os
import logging

logger = logging.getLogger(__name__)


# Module constants for file upload validation
ALLOWED_EXTENSIONS = ['.pdf', '.jpg', '.jpeg', '.png']
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
MAX_IMAGE_SIZE = 6 * 1024 * 1024  # 6MB

# MIME type mapping for allowed extensions
ALLOWED_MIME_TYPES = {
    '.pdf': ['application/pdf'],
    '.jpg': ['image/jpeg'],
    '.jpeg': ['image/jpeg'],
    '.png': ['image/png'],
}


def validate_file_size(value):
    """
    Validate that file size is within allowed limit
    
    Args:
        value: Uploaded file object
        
    Raises:
        ValidationError: If file size exceeds limit
    """
    filesize = value.size
    
    if filesize > MAX_FILE_SIZE:
        raise ValidationError(_('File size must be less than 10MB. Current size: %(size)s MB') % 
                            {'size': round(filesize / (1024 * 1024), 2)})


def validate_file_extension(value):
    """
    Validate that file has allowed extension
    
    Args:
        value: Uploaded file object
        
    Raises:
        ValidationError: If file extension is not allowed
    """
    ext = os.path.splitext(value.name)[1].lower()
    
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            _('File type not allowed. Allowed types: %(allowed)s') % 
            {'allowed': ', '.join(ALLOWED_EXTENSIONS)}
        )


def validate_file_mime_type(value):
    """
    Validate that file MIME type matches allowed types for its extension
    
    Args:
        value: Uploaded file object
        
    Raises:
        ValidationError: If MIME type is not allowed
    """
    ext = os.path.splitext(value.name)[1].lower()
    expected_types = ALLOWED_MIME_TYPES.get(ext, [])
    
    if expected_types and value.content_type not in expected_types:
        raise ValidationError(
            _('Invalid file content. Expected %(expected)s but got %(actual)s.') %
            {'expected': ' or '.join(expected_types), 'actual': value.content_type}
        )


def validate_no_virus(value):
    """
    Scan uploaded file for viruses using ClamAV.
    
    Requires CLAMAV_HOST setting (default: localhost).
    If ClamAV is not available, logs a warning and allows the file.
    In production, CLAMAV_HOST should be set and ClamAV daemon must be running.
    
    Args:
        value: Uploaded file object
        
    Raises:
        ValidationError: If virus is detected or scanner is unavailable in strict mode
    """
    clamav_host = getattr(settings, 'CLAMAV_HOST', None)
    
    # If no ClamAV host configured, skip virus scanning but log warning
    if not clamav_host:
        logger.warning(
            "Virus scanning skipped: CLAMAV_HOST not configured. "
            "Set CLAMAV_HOST in settings to enable virus scanning."
        )
        return
    
    try:
        import clamd
        cd = clamd.ClamdNetworkSocket(host=clamav_host, port=getattr(settings, 'CLAMAV_PORT', 3310))
        
        # Reset file pointer and scan
        value.seek(0)
        result = cd.instream(value)
        value.seek(0)
        
        if result and result.get('stream'):
            scan_result = result['stream']
            if scan_result[0] == 'FOUND':
                raise ValidationError(
                    _('Security threat detected in file "%(filename)s". Upload rejected.') %
                    {'filename': value.name}
                )
    except ValidationError:
        raise
    except ImportError:
        logger.error("python-clamd is not installed. Install it to enable virus scanning.")
        raise ValidationError(_('Virus scanner is not available. Please contact support.'))
    except Exception as e:
        logger.error(f"ClamAV scan failed: {e}")
        raise ValidationError(
            _('Unable to scan file for viruses. Please try again or contact support.')
        )


def validate_verification_document(value):
    """
    Combined validation for verification documents
    
    Checks file size, extension, MIME type, and viruses
    
    Args:
        value: Uploaded file object
        
    Raises:
        ValidationError: If any validation fails
    """
    validate_file_size(value)
    validate_file_extension(value)
    validate_file_mime_type(value)
    validate_no_virus(value)


def validate_image_file(value):
    """
    Additional validation for image files
    
    Args:
        value: Uploaded file object
        
    Raises:
        ValidationError: If image is invalid or too large
    """
    ext = os.path.splitext(value.name)[1].lower()
    
    # Only validate if it's an image
    if ext in ['.jpg', '.jpeg', '.png']:
        # Check if it's a valid image
        try:
            get_image_dimensions(value)
        except:
            raise ValidationError(_('Uploaded file is not a valid image'))
        
        # Additional image size check
        if value.size > MAX_IMAGE_SIZE:
            raise ValidationError(_('Image size must be less than 6MB. Current size: %(size)s MB') %
                                {'size': round(value.size / (1024 * 1024), 2)})
