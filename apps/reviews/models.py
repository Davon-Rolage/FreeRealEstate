from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class AgentReview(models.Model):
    agent = models.ForeignKey('agents.AgentProfile', on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField()
    TRANSACTION_CHOICES = [
        ('buy', 'Buy'),
        ('sell', 'Sell'),
        ('rent', 'Rent'),
    ]
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['agent', 'user']
        verbose_name = _('Agent Review')
        verbose_name_plural = _('Agent Reviews')

    def __str__(self):
        return f"{self.agent} - {self.user.email} - {self.rating} stars"
