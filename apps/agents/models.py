from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.urls import reverse


class Agency(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    address = models.TextField()
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    website = models.URLField(blank=True)
    logo = models.ImageField(upload_to='agency_logos/', blank=True)
    license_number = models.CharField(max_length=50, blank=True)
    established_year = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Agency')
        verbose_name_plural = _('Agencies')

    def __str__(self):
        return self.name


class AgentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='agent_profile')
    agency = models.ForeignKey(Agency, on_delete=models.SET_NULL, null=True, blank=True, related_name='agent_profiles')
    license_number = models.CharField(max_length=50, blank=True)
    bio = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)
    verification_documents = models.JSONField(default=list, blank=True)
    years_of_experience = models.PositiveIntegerField(default=0)
    specialties = models.CharField(max_length=255, blank=True)
    languages = models.CharField(max_length=255, blank=True)
    service_areas = models.JSONField(default=list, blank=True)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    total_sales = models.PositiveIntegerField(default=0)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    social_links = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Agent Profile')
        verbose_name_plural = _('Agent Profiles')

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.email} - Agent"

    def get_absolute_url(self):
        return reverse('agents:detail', kwargs={'username': self.user.username})

    def get_visible_listings_count(self):
        return self.user.listings.filter(is_public=True).count()

    def get_sold_listings_count(self):
        return self.user.listings.filter(availability__code='sold').count()
