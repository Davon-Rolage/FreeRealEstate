from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from utils.validators import validate_image_size, validate_image_format


class User(AbstractUser):
    email = models.EmailField(_('email address'), unique=True)
    username = models.CharField(_('username'), max_length=50, unique=True)
    first_name = models.CharField(_('first name'), max_length=50, blank=True)
    last_name = models.CharField(_('last name'), max_length=50, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    is_agent = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    date_of_birth = models.DateField(null=True, blank=True)
    password_updated_at = models.DateTimeField(_('password updated at'), null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    objects = UserManager()

    class Meta:
        verbose_name = _('User')
        verbose_name_plural = _('Users')

    def __str__(self):
        return self.email

    def set_password(self, raw_password):
        super().set_password(raw_password)
        self.password_updated_at = timezone.now()


class Profile(models.Model):
    """User profile for personal info and preferences. Agent data lives in AgentProfile."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')

    # Basic Profile Fields
    profile_picture = models.ImageField(
        upload_to='profile_pics/',
        blank=True,
        validators=[
            validate_image_size,
            validate_image_format,
        ],
    )
    bio = models.TextField(max_length=500, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=100, blank=True)
    website = models.URLField(blank=True)
    social_links = models.JSONField(default=dict, blank=True)

    # User Preferences
    preferred_language = models.CharField(max_length=10, default='en',
                                        help_text=_("Preferred interface language"))
    email_notifications = models.BooleanField(default=True,
                                            help_text=_("Receive email notifications"))
    push_notifications = models.BooleanField(default=True,
                                           help_text=_("Receive push notifications"))
    message_popup_notifications = models.BooleanField(default=True,
                                                     help_text=_("Show popup notifications for new messages"))
    saved_searches = models.JSONField(default=list, blank=True,
                                    help_text=_("Saved property searches"))

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Profile')
        verbose_name_plural = _('Profiles')

    def __str__(self):
        return f"{self.user.email} Profile"

    @property
    def is_agent_profile(self):
        """Check if this user has agent privileges"""
        return self.user.is_agent

    @property
    def display_name(self):
        """Get the best display name for the user"""
        if self.user.get_full_name():
            return self.user.get_full_name()
        return self.user.username

    @property
    def has_complete_agent_profile(self):
        """Check if agent has completed all required fields via AgentProfile"""
        if not self.is_agent_profile:
            return False
        if not hasattr(self.user, 'agent_profile'):
            return False
        agent_profile = self.user.agent_profile
        return bool(agent_profile.license_number and agent_profile.phone and agent_profile.bio)


class BlockedUser(models.Model):
    """Model to track blocked users"""
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_users')
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_by_users')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('Blocked User')
        verbose_name_plural = _('Blocked Users')
        indexes = [
            models.Index(fields=['blocker', 'blocked']),
            models.Index(fields=['blocked']),
        ]
        unique_together = ['blocker', 'blocked']
    
    def __str__(self):
        return f"{self.blocker.email} blocked {self.blocked.email}"


