"""
Custom validators for agent app
"""
from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions
from django.utils.translation import gettext_lazy as _
import os


def validate_file_size(value):
    """
    Validate that file size is within allowed limit (10MB)
    
    Args:
        value: Uploaded file object
        
    Raises:
        ValidationError: If file size exceeds limit
    """
    filesize = value.size
    
    if filesize > 10 * 1024 * 1024:  # 10MB
        raise ValidationError(_('File size must be less than 10MB. Current size: %(size)s MB') % 
                            {'size': round(filesize / (1024 * 1024), 2)})


def validate_file_extension(value):
    """
    Validate that file has allowed extension
    
    Allowed extensions: pdf, jpg, jpeg, png
    
    Args:
        value: Uploaded file object
        
    Raises:
        ValidationError: If file extension is not allowed
    """
    ext = os.path.splitext(value.name)[1].lower()
    
    allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
    
    if ext not in allowed_extensions:
        raise ValidationError(
            _('File type not allowed. Allowed types: %(allowed)s') % 
            {'allowed': ', '.join(allowed_extensions)}
        )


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
        
        # Additional image size check (max 5MB for images)
        if value.size > 5 * 1024 * 1024:  # 5MB
            raise ValidationError(_('Image size must be less than 5MB. Current size: %(size)s MB') % 
                                {'size': round(value.size / (1024 * 1024), 2)})
