from django.db import models
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
from django.core.validators import MinLengthValidator, MaxLengthValidator


class Thread(models.Model):
    """
    A conversation thread between two users
    """
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_threads')
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_threads')
    subject = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    is_pinned_by_sender = models.BooleanField(default=False)
    is_pinned_by_recipient = models.BooleanField(default=False)
    deleted_by_sender = models.BooleanField(default=False, help_text="Thread deleted by sender")
    deleted_by_recipient = models.BooleanField(default=False, help_text="Thread deleted by recipient")
    
    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['sender', 'recipient']),
            models.Index(fields=['updated_at']),
            models.Index(fields=['created_at']),
            models.Index(fields=['deleted_by_sender']),
            models.Index(fields=['deleted_by_recipient']),
        ]
    
    def __str__(self):
        participants = f"{self.sender.username} → {self.recipient.username}"
        return f"{participants}: {self.subject or 'No subject'}"
    
    def is_saved_messages(self):
        """Check if this is a 'Saved Messages' thread (conversation with self)"""
        return self.sender == self.recipient
    
    def is_pinned_by(self, user):
        """Check if thread is pinned by a specific user"""
        if self.sender == user:
            return self.is_pinned_by_sender
        elif self.recipient == user:
            return self.is_pinned_by_recipient
        return False
    
    def toggle_pin(self, user):
        """Toggle pin status for a user"""
        if self.sender == user:
            self.is_pinned_by_sender = not self.is_pinned_by_sender
            self.save(update_fields=['is_pinned_by_sender'])
            return self.is_pinned_by_sender
        elif self.recipient == user:
            self.is_pinned_by_recipient = not self.is_pinned_by_recipient
            self.save(update_fields=['is_pinned_by_recipient'])
            return self.is_pinned_by_recipient
        return False
    
    def get_last_message(self):
        """Get the most recent message in this thread"""
        return self.messages.order_by('-created_at').first()
    
    def get_unread_count(self, user):
        """Get count of unread messages for a specific user"""
        return self.messages.filter(is_read=False).exclude(sender=user).count()
    
    def mark_as_read(self, user):
        """Mark all messages in thread as read for a user"""
        self.messages.filter(is_read=False).exclude(sender=user).update(is_read=True)
        # Invalidate unread count cache
        from django.core.cache import cache
        cache.delete(f'unread_count:{user.id}')

    @classmethod
    def get_or_create_thread(cls, user1, user2, subject=''):
        """
        Get or create a thread between two users.
        user1 is treated as the initiator (sender) and user2 as recipient.
        For saved messages (user1 == user2), sender and recipient are the same.
        Looks up in both directions to prevent duplicate threads.
        """
        if user1.id == user2.id:
            # Saved messages thread
            thread = cls.objects.filter(
                sender=user1, recipient=user1, is_active=True
            ).first()
            if not thread:
                thread = cls.objects.create(
                    sender=user1, recipient=user1, subject=subject or 'Saved Messages'
                )
            return thread

        # Look for existing thread in either direction
        thread = cls.objects.filter(
            (Q(sender=user1, recipient=user2) | Q(sender=user2, recipient=user1)),
            is_active=True
        ).first()

        if not thread:
            thread = cls.objects.create(
                sender=user1, recipient=user2, subject=subject
            )
        return thread


class Message(models.Model):
    """
    An individual message within a thread
    """
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField(
        validators=[
            MinLengthValidator(1, 'Message cannot be empty'),
            MaxLengthValidator(2000, 'Message cannot exceed 2000 characters')
        ]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(blank=True, null=True)
    deleted_for_sender = models.BooleanField(default=False)
    deleted_for_recipient = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['thread', 'created_at']),
            models.Index(fields=['sender', 'created_at']),
            models.Index(fields=['is_read']),
        ]
    
    def __str__(self):
        # Return a user-friendly format for notifications
        content_preview = self.content[:50] + '...' if len(self.content) > 50 else self.content
        return f"New message: {content_preview}"
    
    def mark_as_read(self):
        """Mark message as read"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    def is_visible_to(self, user):
        """Check if message is visible to a specific user"""
        if self.sender == user:
            return not self.deleted_for_sender
        else:
            return not self.deleted_for_recipient
    
    def delete_for_user(self, user, delete_for_both=False):
        """Soft delete message for a user or both users"""
        if delete_for_both and self.sender == user:
            self.deleted_for_sender = True
            self.deleted_for_recipient = True
            self.save(update_fields=['deleted_for_sender', 'deleted_for_recipient'])
        elif self.sender == user:
            self.deleted_for_sender = True
            self.save(update_fields=['deleted_for_sender'])
        else:
            self.deleted_for_recipient = True
            self.save(update_fields=['deleted_for_recipient'])
    
    def save(self, *args, **kwargs):
        """Update thread's updated_at when saving message"""
        super().save(*args, **kwargs)
        # Use update() to avoid full save() overhead and signal side effects
        Thread.objects.filter(pk=self.thread_id).update(updated_at=timezone.now())
        # Invalidate unread count cache for recipient
        from django.core.cache import cache
        recipient = self.thread.recipient if self.thread.sender_id == self.sender_id else self.thread.sender
        if recipient:
            cache.delete(f'unread_count:{recipient.id}')
