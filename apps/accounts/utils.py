from django.core.cache import cache
from django.contrib import messages
from django.utils import timezone
import hashlib


def get_cache_key(identifier, attempt_type='username'):
    """Generate a cache key for login attempts"""
    if attempt_type == 'username':
        # Hash the username to avoid cache key issues with special characters
        hash_obj = hashlib.md5(identifier.encode())
        return f"login_attempts_username_{hash_obj.hexdigest()}"
    else:
        return f"login_attempts_ip_{identifier}"


def record_failed_login(username, ip_address):
    """Record a failed login attempt for both username and IP"""
    username_key = get_cache_key(username, 'username')
    ip_key = get_cache_key(ip_address, 'ip')
    
    # Get current attempts or initialize to 0
    username_attempts = cache.get(username_key, 0)
    ip_attempts = cache.get(ip_key, 0)
    
    # Increment and save
    username_attempts += 1
    ip_attempts += 1
    
    cache.set(username_key, username_attempts, timeout=86400)  # 24 hours
    cache.set(ip_key, ip_attempts, timeout=86400)  # 24 hours
    
    return username_attempts, ip_attempts


def is_login_blocked(username, ip_address):
    """Check if username or IP is blocked due to too many failed attempts"""
    username_key = get_cache_key(username, 'username')
    ip_key = get_cache_key(ip_address, 'ip')
    
    username_attempts = cache.get(username_key, 0)
    ip_attempts = cache.get(ip_key, 0)
    
    return username_attempts >= 15 or ip_attempts >= 15


def clear_failed_login_attempts(username, ip_address):
    """Clear failed login attempts after successful login"""
    username_key = get_cache_key(username, 'username')
    ip_key = get_cache_key(ip_address, 'ip')
    
    cache.delete(username_key)
    cache.delete(ip_key)


def get_remaining_attempts(username, ip_address):
    """Get remaining attempts before block"""
    username_key = get_cache_key(username, 'username')
    ip_key = get_cache_key(ip_address, 'ip')
    
    username_attempts = cache.get(username_key, 0)
    ip_attempts = cache.get(ip_key, 0)
    
    remaining_username = max(0, 15 - username_attempts)
    remaining_ip = max(0, 15 - ip_attempts)
    
    return min(remaining_username, remaining_ip)
