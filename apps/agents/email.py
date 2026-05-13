"""
Email notifications for the agents app verification system.
"""
import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse

logger = logging.getLogger(__name__)

User = get_user_model()


def _get_site_url():
    return getattr(settings, 'SITE_URL', '')


def _get_brand_name():
    return getattr(settings, 'BRAND_NAME', 'FreeRealEstate')


def notify_moderators_of_new_verification(verification_request):
    """Send email to moderators when a new verification request is submitted."""
    site_url = _get_site_url()
    brand_name = _get_brand_name()
    agent = verification_request.agent_profile.user
    agent_profile = verification_request.agent_profile

    context = {
        'agent_name': agent.get_full_name() or agent.email,
        'agent_email': agent.email,
        'license_number': agent_profile.license_number,
        'agency_name': agent_profile.agency.name if agent_profile.agency else None,
        'submitted_at': verification_request.submitted_at,
        'review_url': f"{site_url}{reverse('agents:verification_detail', kwargs={'pk': verification_request.pk})}",
        'brand_name': brand_name,
    }

    html_message = render_to_string('emails/verification_moderator_notification.html', context)
    text_message = (
        f"New agent verification request from {context['agent_name']}.\n\n"
        f"Review at: {context['review_url']}"
    )

    try:
        moderators_group = Group.objects.get(name='agency_moderators')
        moderator_emails = [
            u.email for u in moderators_group.user_set.filter(is_active=True, email__isnull=False)
            if u.email
        ]
        if moderator_emails:
            send_mail(
                subject=f'[{brand_name}] New Agent Verification Request',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=moderator_emails,
                html_message=html_message,
                fail_silently=True,
            )
            logger.info(f"Sent moderator notification for verification #{verification_request.pk}")
    except Group.DoesNotExist:
        logger.warning("agency_moderators group not found - cannot send email notifications")
    except Exception as e:
        logger.error(f"Error sending moderator notification: {e}")


def notify_agent_of_approval(verification_request):
    """Send email to agent when their verification is approved."""
    site_url = _get_site_url()
    brand_name = _get_brand_name()
    agent = verification_request.agent_profile.user

    context = {
        'agent_name': agent.get_full_name() or agent.email,
        'dashboard_url': f"{site_url}{reverse('accounts:dashboard')}",
        'brand_name': brand_name,
    }

    html_message = render_to_string('emails/verification_agent_approved.html', context)
    text_message = (
        f"Congratulations {context['agent_name']}!\n\n"
        f"Your agent verification has been approved on {brand_name}.\n\n"
        f"Visit your dashboard: {context['dashboard_url']}"
    )

    try:
        send_mail(
            subject=f'[{brand_name}] Agent Verification Approved',
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[agent.email],
            html_message=html_message,
            fail_silently=True,
        )
        logger.info(f"Sent approval email to agent {agent.email}")
    except Exception as e:
        logger.error(f"Error sending approval email: {e}")


def notify_agent_of_rejection(verification_request):
    """Send email to agent when their verification is rejected."""
    site_url = _get_site_url()
    brand_name = _get_brand_name()
    agent = verification_request.agent_profile.user

    context = {
        'agent_name': agent.get_full_name() or agent.email,
        'rejection_reason': verification_request.rejection_reason,
        'resubmit_url': f"{site_url}{reverse('agents:verification_resubmit')}",
        'brand_name': brand_name,
    }

    html_message = render_to_string('emails/verification_agent_rejected.html', context)
    text_message = (
        f"Hi {context['agent_name']},\n\n"
        f"Your agent verification has been rejected.\n\n"
        f"Reason: {verification_request.rejection_reason or 'No reason provided'}\n\n"
        f"Resubmit: {context['resubmit_url']}"
    )

    try:
        send_mail(
            subject=f'[{brand_name}] Agent Verification Update',
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[agent.email],
            html_message=html_message,
            fail_silently=True,
        )
        logger.info(f"Sent rejection email to agent {agent.email}")
    except Exception as e:
        logger.error(f"Error sending rejection email: {e}")


def send_pending_verification_reminders():
    """Send reminder emails to moderators about pending verification requests."""
    from .models import AgentVerificationRequest
    from django.utils import timezone
    from datetime import timedelta

    site_url = _get_site_url()
    brand_name = _get_brand_name()

    # Find pending requests older than 7 days
    cutoff = timezone.now() - timedelta(days=7)
    pending_requests = AgentVerificationRequest.objects.filter(
        status__in=[
            AgentVerificationRequest.Status.PENDING,
            AgentVerificationRequest.Status.RESUBMITTED,
        ],
        submitted_at__lt=cutoff,
    ).select_related('agent_profile__user')

    if not pending_requests.exists():
        return 0

    context = {
        'pending_requests': list(pending_requests),
        'site_url': site_url,
        'list_url': f"{site_url}{reverse('agents:verification_list')}",
        'brand_name': brand_name,
    }

    html_message = render_to_string('emails/verification_moderator_reminder.html', context)
    text_message = (
        f"Reminder: {pending_requests.count()} verification request(s) are pending review "
        f"for more than 7 days.\n\n"
        f"View all requests: {context['list_url']}"
    )

    try:
        moderators_group = Group.objects.get(name='agency_moderators')
        moderator_emails = [
            u.email for u in moderators_group.user_set.filter(is_active=True, email__isnull=False)
            if u.email
        ]
        if moderator_emails:
            send_mail(
                subject=f'[{brand_name}] Pending Verification Reminder',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=moderator_emails,
                html_message=html_message,
                fail_silently=True,
            )
            logger.info(f"Sent reminder for {pending_requests.count()} pending requests")
            return pending_requests.count()
    except Group.DoesNotExist:
        logger.warning("agency_moderators group not found - cannot send reminder emails")
    except Exception as e:
        logger.error(f"Error sending reminder emails: {e}")

    return 0
