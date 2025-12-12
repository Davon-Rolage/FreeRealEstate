from django import template
from django.utils.http import urlencode
import urllib.parse

register = template.Library()


@register.filter
def user_avatar(user):
    """
    Generate a default avatar URL for a user using UI Avatars service
    or return the profile picture if it exists.
    """
    if hasattr(user, 'profile') and user.profile.profile_picture:
        return user.profile.profile_picture.url
    
    # Use UI Avatars service for default avatars
    name = user.get_full_name() or user.username
    # URL encode the name
    encoded_name = urllib.parse.quote(name)
    
    # Generate avatar with: background color, name, size, and format
    return f"https://ui-avatars.com/api/?name={encoded_name}&background=random&size=128&format=png"
