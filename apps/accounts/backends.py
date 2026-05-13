from django.contrib.auth.backends import ModelBackend
from django.db.models import Q
from .models import User


class EmailOrUsernameBackend(ModelBackend):
    """
    Custom authentication backend that allows users to log in
    with either their email address or username.
    Also handles reactivation of deactivated accounts.
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        
        try:
            # Try to find user by email or username
            user = User.objects.get(Q(email__iexact=username) | Q(username__iexact=username))
        except User.DoesNotExist:
            # Run the default password hasher once to reduce timing attacks
            User().set_password(password)
            return None
        except User.MultipleObjectsReturned:
            # If somehow multiple users match, try email first
            user = User.objects.filter(email__iexact=username).first()
            if not user:
                user = User.objects.filter(username__iexact=username).first()
        
        if user and user.check_password(password):
            # Don't allow login for inactive (unverified) accounts
            if not user.is_active:
                return None
            return user
        
        return None
    
    def user_can_authenticate(self, user):
        """
        Inactive users cannot authenticate (prevents login for unverified accounts).
        """
        return user.is_active
