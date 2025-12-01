from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    email = models.EmailField(_('email address'), unique=True)
    phone_number = models.CharField(max_length=20, blank=True)
    is_agent = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    date_of_birth = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = _('User')
        verbose_name_plural = _('Users')

    def __str__(self):
        return self.email


class Profile(models.Model):
    """Unified profile model for all users (regular users and agents)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    
    # Basic Profile Fields (All Users)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True)
    bio = models.TextField(max_length=500, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=100, blank=True)
    website = models.URLField(blank=True)
    social_links = models.JSONField(default=dict, blank=True)
    
    # Agent-Specific Fields (Optional - only used when user.is_agent = True)
    license_number = models.CharField(max_length=50, blank=True, 
                                   help_text=_("Required for agents"))
    agency = models.ForeignKey('agents.Agency', on_delete=models.SET_NULL, 
                              null=True, blank=True,
                              related_name='agents',
                              help_text=_("Optional for agents"))
    years_of_experience = models.PositiveIntegerField(default=0,
                                                     help_text=_("Years of professional experience"))
    specialties = models.CharField(max_length=255, blank=True,
                                 help_text=_("Comma-separated specialties"))
    languages = models.CharField(max_length=255, blank=True,
                               help_text=_("Comma-separated languages"))
    service_areas = models.JSONField(default=list, blank=True,
                                   help_text=_("List of service areas/regions"))
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, 
                                        null=True, blank=True,
                                        help_text=_("Commission rate percentage"))
    
    # Verification and Performance Fields
    is_verified_agent = models.BooleanField(default=False,
                                          help_text=_("Whether this agent is verified"))
    verification_documents = models.JSONField(default=list, blank=True,
                                             help_text=_("Uploaded verification documents"))
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, 
                                       default=0,
                                       help_text=_("Average rating from reviews"))
    total_sales = models.PositiveIntegerField(default=0,
                                            help_text=_("Total number of sales completed"))
    
    # User Preferences
    preferred_language = models.CharField(max_length=10, default='en',
                                        help_text=_("Preferred interface language"))
    email_notifications = models.BooleanField(default=True,
                                            help_text=_("Receive email notifications"))
    push_notifications = models.BooleanField(default=True,
                                           help_text=_("Receive push notifications"))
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
        """Check if agent has completed all required fields"""
        if not self.is_agent_profile:
            return False
        required_fields = ['license_number', 'phone', 'bio']
        return all(getattr(self, field) for field in required_fields)

    def get_specialties_list(self):
        """Return specialties as a list"""
        if self.specialties:
            return [s.strip() for s in self.specialties.split(',') if s.strip()]
        return []

    def get_languages_list(self):
        """Return languages as a list"""
        if self.languages:
            return [l.strip() for l in self.languages.split(',') if l.strip()]
        return []


# Keep the old models for backward compatibility during migration
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='userprofile_old')
    preferred_language = models.CharField(max_length=10, default='en')
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)
    saved_searches = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = _('User Profile (Legacy)')
        verbose_name_plural = _('User Profiles (Legacy)')

    def __str__(self):
        return f"{self.user.email} Profile (Legacy)"
