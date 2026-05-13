from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.contrib import messages
from hijack.signals import hijack_started, hijack_ended
from allauth.account.signals import email_confirmed
from allauth.account.adapter import get_adapter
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


@receiver(email_confirmed)
def activate_user_on_email_confirmation(sender, request, email_address, **kwargs):
    """
    When a user confirms their email, activate the account if it was inactive.
    This replicates the old ActivateAccountView behavior inside allauth's flow.
    """
    user = email_address.user
    if not user.is_active:
        user.is_active = True
        user.save(update_fields=["is_active"])
        # Log the user in manually since they were inactive during allauth's
        # normal login_on_verification check.
        adapter = get_adapter(request)
        adapter.login(request, user)
        messages.success(request, "Your account has been activated successfully!")
        logger.info(f"User {user.email} activated via email confirmation.")
