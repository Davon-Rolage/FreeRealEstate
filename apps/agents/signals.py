from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import Group
from .models import AgentVerificationRequest
from apps.notifications.models import Notification


@receiver(post_save, sender=AgentVerificationRequest)
def notify_moderators_of_new_request(sender, instance, created, **kwargs):
    """Send notification to moderators when a new verification request is created or resubmitted"""
    # Only notify for new pending requests or resubmitted requests
    if not created:
        return
    
    if instance.status == AgentVerificationRequest.Status.PENDING:
        try:
            moderators_group = Group.objects.get(name='moderators')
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
