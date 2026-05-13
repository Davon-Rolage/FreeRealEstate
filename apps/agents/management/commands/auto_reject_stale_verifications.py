"""
Management command to auto-reject stale verification requests.

Usage:
    python manage.py auto_reject_stale_verifications [--dry-run]
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from django.conf import settings

from apps.agents.models import AgentVerificationRequest


class Command(BaseCommand):
    help = 'Automatically reject pending verification requests older than N days'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be rejected without making changes',
        )
        parser.add_argument(
            '--days',
            type=int,
            help='Number of days before a request is considered stale '
                 '(default: AGENT_VERIFICATION_EXPIRY_DAYS or 30)',
        )

    def handle(self, *args, **options):
        expiry_days = options['days'] or getattr(settings, 'AGENT_VERIFICATION_EXPIRY_DAYS', 30)
        cutoff = timezone.now() - timedelta(days=expiry_days)
        
        stale_requests = AgentVerificationRequest.objects.filter(
            status__in=[
                AgentVerificationRequest.Status.PENDING,
                AgentVerificationRequest.Status.RESUBMITTED,
            ],
            submitted_at__lt=cutoff,
        ).select_related('agent_profile__user')
        
        self.stdout.write(
            f"Found {stale_requests.count()} request(s) pending for more than "
            f"{expiry_days} day(s)"
        )
        
        if options['dry_run']:
            for req in stale_requests:
                self.stdout.write(
                    f"  Would reject: {req.agent_profile.user.email} "
                    f"(submitted {req.submitted_at.date()})"
                )
            return
        
        rejected_count = 0
        for request in stale_requests:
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
            self.stdout.write(
                self.style.SUCCESS(
                    f"Rejected: {request.agent_profile.user.email} "
                    f"(submitted {request.submitted_at.date()})"
                )
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f"\nAuto-rejected {rejected_count} stale verification request(s)"
            )
        )
