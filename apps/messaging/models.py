from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db.models import Q

User = get_user_model()


class Thread(models.Model):
    """
    A conversation thread between two users
    """
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_threads')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_threads')
    subject = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['sender', 'recipient']),
            models.Index(fields=['updated_at']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        participants = f"{self.sender.username} → {self.recipient.username}"
        return f"{participants}: {self.subject or 'No subject'}"
    
    def get_last_message(self):
        """Get the most recent message in this thread"""
        return self.messages.order_by('-created_at').first()
    
    def get_unread_count(self, user):
        """Get count of unread messages for a specific user"""
        return self.messages.filter(is_read=False).exclude(sender=user).count()
    
    def mark_as_read(self, user):
        """Mark all messages in thread as read for a user"""
        self.messages.filter(is_read=False).exclude(sender=user).update(is_read=True)


class Message(models.Model):
    """
    An individual message within a thread
    """
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(blank=True, null=True)
    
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
    
    def save(self, *args, **kwargs):
        """Update thread's updated_at when saving message"""
        super().save(*args, **kwargs)
        self.thread.save()  # This will update the thread's updated_at field
