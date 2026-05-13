from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.urls import reverse
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from .validators import validate_file_size, validate_file_extension, validate_file_mime_type


class AgentVerificationRequest(models.Model):
    """Track agent verification requests and their status"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending')
        APPROVED = 'approved', _('Approved')
        REJECTED = 'rejected', _('Rejected')
        RESUBMITTED = 'resubmitted', _('Resubmitted')
        CANCELLED = 'cancelled', _('Cancelled')
    
    agent_profile = models.OneToOneField(
        'AgentProfile', 
        on_delete=models.CASCADE, 
        related_name='verification_request'
    )
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.PENDING
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='reviewed_verifications'
    )
    rejection_reason = models.TextField(blank=True)
    notes = models.TextField(blank=True, help_text=_("Additional notes from the agent"))
    resubmitted_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cancelled_verifications'
    )
    
    class Meta:
        verbose_name = _('Agent Verification Request')
        verbose_name_plural = _('Agent Verification Requests')
        ordering = ['-submitted_at']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._history_user = None
        self._history_notes = ''
    
    def __str__(self):
        return f"Verification request for {self.agent_profile.user.get_full_name() or self.agent_profile.user.email}"
    
    def save(self, *args, **kwargs):
        """Override save to track status changes in history"""
        if self.pk:
            try:
                old = AgentVerificationRequest.objects.get(pk=self.pk)
                if old.status != self.status:
                    VerificationRequestHistory.objects.create(
                        verification_request=self,
                        old_status=old.status,
                        new_status=self.status,
                        changed_by=self._history_user,
                        notes=self._history_notes
                    )
            except AgentVerificationRequest.DoesNotExist:
                pass
        super().save(*args, **kwargs)
    
    def approve(self, reviewer):
        """Approve the verification request"""
        self._history_user = reviewer
        self._history_notes = 'Request approved'
        self.status = self.Status.APPROVED
        self.reviewed_at = timezone.now()
        self.reviewed_by = reviewer
        self.save()
        self.agent_profile.is_verified = True
        self.agent_profile.save()
    
    def reject(self, reviewer, reason):
        """Reject the verification request"""
        self._history_user = reviewer
        self._history_notes = f'Rejected: {reason}'
        self.status = self.Status.REJECTED
        self.reviewed_at = timezone.now()
        self.reviewed_by = reviewer
        self.rejection_reason = reason
        self.save()
    
    def resubmit(self, notes=''):
        """Resubmit a rejected request"""
        self._history_notes = f'Resubmitted: {notes}' if notes else 'Request resubmitted'
        self.status = self.Status.RESUBMITTED
        self.notes = notes
        self.resubmitted_at = timezone.now()
        self.reviewed_at = None
        self.reviewed_by = None
        self.rejection_reason = ''
        self.save()


class VerificationRequestHistory(models.Model):
    """Track status changes for verification requests"""
    verification_request = models.ForeignKey(
        AgentVerificationRequest,
        on_delete=models.CASCADE,
        related_name='history'
    )
    old_status = models.CharField(
        max_length=20,
        choices=AgentVerificationRequest.Status.choices,
        blank=True
    )
    new_status = models.CharField(
        max_length=20,
        choices=AgentVerificationRequest.Status.choices
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verification_history_changes'
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        verbose_name = _('Verification Request History')
        verbose_name_plural = _('Verification Request Histories')
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.verification_request} - {self.old_status} → {self.new_status}"


class VerificationDocument(models.Model):
    """Store verification documents uploaded by agents"""
    verification_request = models.ForeignKey(
        AgentVerificationRequest,
        on_delete=models.CASCADE,
        related_name='documents'
    )
    file = models.FileField(
        upload_to='verification_documents/%Y/%m/',
        verbose_name=_("Document"),
        validators=[validate_file_size, validate_file_extension, validate_file_mime_type]
    )
    filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_type = models.CharField(max_length=10)  # e.g., 'pdf', 'jpg', 'png'
    
    class Meta:
        verbose_name = _("Verification Document")
        verbose_name_plural = _("Verification Documents")
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.filename} - {self.verification_request.agent_profile.user.email}"
    
    @property
    def is_image(self):
        return self.file_type.lower() in ['jpg', 'jpeg', 'png', 'gif', 'webp']
    
    @property
    def is_pdf(self):
        return self.file_type.lower() == 'pdf'


class Agency(models.Model):
    """Real estate agency model.
    
    Represents a real estate agency that employs agents.
    Stores agency information including contact details, license,
    and branding.
    """
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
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
    """Agent profile model extending user information.
    
    Links to Django's User model and stores agent-specific
    information like license, specialties, service areas,
    and verification status.
    """
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='agent_profile')
    agency = models.ForeignKey(Agency, on_delete=models.SET_NULL, null=True, blank=True, related_name='agent_profiles')
    license_number = models.CharField(max_length=50, blank=True)
    bio = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)
    specialties = models.CharField(max_length=255, blank=True)
    languages = models.CharField(max_length=255, blank=True)
    service_areas = models.JSONField(default=list, blank=True)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    social_links = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Agent Profile')
        verbose_name_plural = _('Agent Profiles')

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.email} - Agent"

    def get_absolute_url(self):
        """Return the URL for this agent's detail page.
        
        Returns:
            str: URL path to agent detail view
        """
        return reverse('agents:detail', kwargs={'username': self.user.username})

    def get_visible_listings_count(self):
        """Count of public listings for this agent.
        
        Returns:
            int: Number of public listings
        """
        return self.user.listings.filter(is_public=True).count()

    def properties_sold(self):
        """Count of properties marked as sold.
        
        Returns:
            int: Number of sold properties
        """
        return self.user.listings.filter(availability__code='sold').count()
