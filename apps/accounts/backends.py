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
            # Try to find user by email or username (including inactive users for reactivation)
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
            # If user is inactive (deactivated), reactivate them
            if not user.is_active:
                # Check if this is a deactivated account (not a deleted one)
                # Deleted accounts have anonymized usernames starting with 'deleted_'
                if not user.username.startswith('deleted_'):
                    user.is_active = True
                    user.save()
                    # Store flag to show reactivation message
                    if request:
                        request.session['account_reactivated'] = True
                else:
                    # This is a deleted account, don't allow login
                    return None
            return user
        
        return None
    
    def user_can_authenticate(self, user):
        """
        Override to allow inactive users to authenticate for reactivation.
        The authenticate method handles the reactivation logic.
        """
        return True
