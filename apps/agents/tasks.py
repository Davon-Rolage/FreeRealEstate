"""
Celery tasks for the agents app.
"""
import logging

from celery import shared_task
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

from .models import AgentVerificationRequest
from .email import send_pending_verification_reminders

logger = logging.getLogger(__name__)


@shared_task
def auto_reject_stale_verification_requests():
    """
    Automatically reject pending verification requests older than N days.
    Default: 30 days. Configurable via AGENT_VERIFICATION_EXPIRY_DAYS setting.
    """
    expiry_days = getattr(settings, 'AGENT_VERIFICATION_EXPIRY_DAYS', 30)
    cutoff = timezone.now() - timedelta(days=expiry_days)
    
    stale_requests = AgentVerificationRequest.objects.filter(
        status__in=[
            AgentVerificationRequest.Status.PENDING,
            AgentVerificationRequest.Status.RESUBMITTED,
        ],
        submitted_at__lt=cutoff,
    )
    
    rejected_count = 0
    for request in stale_requests:
        try:
            request._history_notes = (
                f'Automatically rejected after {expiry_days} days of inactivity'
            )
            request.status = AgentVerificationRequest.Status.REJECTED
            request.reviewed_at = timezone.now()
            request.rejection_reason = (
                f'Your verification request was automatically rejected because it '
                f'has been pending for more than {expiry_days} days. '
                f'Please resubmit with complete documentation.'
            )
            request.save()
            rejected_count += 1
            logger.info(
                f"Auto-rejected verification request #{request.pk} for "
                f"{request.agent_profile.user.email}"
            )
        except Exception as e:
            logger.error(f"Error auto-rejecting request #{request.pk}: {e}")
    
    logger.info(f"Auto-rejected {rejected_count} stale verification requests")
    return f"Auto-rejected {rejected_count} stale requests"


@shared_task
def send_verification_reminder_emails():
    """
    Send reminder emails to moderators about pending verification requests
    that have been waiting for more than 7 days.
    """
    count = send_pending_verification_reminders()
    return f"Sent reminders for {count} pending requests"
