from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth.models import Group
from django.core.cache import cache
from .models import AgentVerificationRequest, AgentProfile, VerificationDocument
from apps.notifications.models import Notification
from utils.cache_utils import invalidate_agent_cache, agent_list_cache_key


@receiver(post_save, sender=AgentVerificationRequest)
def notify_moderators_of_new_request(sender, instance, created, **kwargs):
    """Send notification to moderators when a new verification request is created or resubmitted"""
    # Only notify for new pending requests or resubmitted requests
    if not created:
        return
    
    if instance.status == AgentVerificationRequest.Status.PENDING:
        try:
            moderators_group = Group.objects.get(name='agency_moderators')
            moderators = moderators_group.user_set.all()
            
            for moderator in moderators:
                Notification.objects.create(
                    user=moderator,
                    title="New Agent Verification Request",
                    message=f"{instance.agent_profile.user.get_full_name() or instance.agent_profile.user.email} has submitted an agent verification request.",
                    notification_type='message',
                    sender_id=instance.agent_profile.user.id
                )
        except Group.DoesNotExist:
            # Moderators group doesn't exist yet - this will be handled when the group is created
            pass
        
        # Send email notification to moderators
        from .email import notify_moderators_of_new_verification
        notify_moderators_of_new_verification(instance)


@receiver(post_save, sender=AgentProfile)
def invalidate_agent_profile_cache(sender, instance, created, **kwargs):
    """Invalidate agent caches when an agent profile is updated."""
    invalidate_agent_cache(instance.id)
    # Agent list uses TTL expiry, but we can also clear it proactively
    # Since we can't pattern-delete, we rely on TTL for list caches


@receiver(post_delete, sender=AgentProfile)
def invalidate_agent_profile_cache_on_delete(sender, instance, **kwargs):
    """Invalidate agent caches when an agent profile is deleted."""
    invalidate_agent_cache(instance.id)


@receiver(post_delete, sender=VerificationDocument)
def delete_verification_document_file(sender, instance, **kwargs):
    """Delete the physical file when a VerificationDocument is deleted."""
    if instance.file:
        try:
            instance.file.delete(save=False)
        except Exception:
            # Log the error but don't prevent deletion
            pass
