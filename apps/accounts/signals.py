from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from hijack.signals import hijack_started, hijack_ended
import logging

logger = logging.getLogger(__name__)
User = get_user_model()


@receiver(hijack_started)
def log_hijack_start(sender, hijacker, hijacked, request, **kwargs):
    """Log when a hijack starts"""
    logger.info(
        f"HIJACK START: Superuser {hijacker.username} (id={hijacker.id}) "
        f"hijacked user {hijacked.username} (id={hijacked.id}) "
        f"from IP {request.META.get('REMOTE_ADDR')}"
    )


@receiver(hijack_ended)
def log_hijack_end(sender, hijacker, hijacked, request, **kwargs):
    """Log when a hijack ends"""
    logger.info(
        f"HIJACK END: Superuser {hijacker.username} (id={hijacker.id}) "
        f"stopped hijacking user {hijacked.username} (id={hijacked.id}) "
        f"from IP {request.META.get('REMOTE_ADDR')}"
    )
