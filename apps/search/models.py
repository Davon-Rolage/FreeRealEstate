from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings


class SavedSearch(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    search_params = models.JSONField()
    email_alerts = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Saved Search')
        verbose_name_plural = _('Saved Searches')

    def __str__(self):
        return f"{self.user.email} - {self.name}"


class SearchHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    search_params = models.JSONField()
    ip_address = models.GenericIPAddressField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Search History')
        verbose_name_plural = _('Search Histories')

    def __str__(self):
        return f"Search by {self.user.email if self.user else 'Anonymous'}"
