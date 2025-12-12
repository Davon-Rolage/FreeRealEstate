from django.contrib.auth import get_user_model
import logging

logger = logging.getLogger(__name__)
User = get_user_model()


def hijack_permission_check(hijacker, hijacked):
    """
    Custom permission check for django-hijack.
    
    Rules:
    1. Only superusers can hijack other users
    2. Cannot hijack other superusers
    3. Cannot hijack inactive users
    4. Cannot hijack yourself
    """
    # Rule 1: Only superusers can hijack
    if not hijacker.is_superuser:
        logger.warning(
            f"Non-superuser {hijacker.username} attempted to hijack {hijacked.username}"
        )
        return False
    
    # Rule 2: Cannot hijack other superusers
    if hijacked.is_superuser:
        logger.warning(
            f"Superuser {hijacker.username} attempted to hijack another superuser {hijacked.username}"
        )
        return False
    
    # Rule 3: Cannot hijack inactive users
    if not hijacked.is_active:
        logger.warning(
            f"Superuser {hijacker.username} attempted to hijack inactive user {hijacked.username}"
        )
        return False
    
    # Rule 4: Cannot hijack yourself
    if hijacker == hijacked:
        logger.warning(
            f"User {hijacker.username} attempted to hijack themselves"
        )
        return False
    
    # Note: IP logging is done in signals.py since request is not available here
    
    return True
