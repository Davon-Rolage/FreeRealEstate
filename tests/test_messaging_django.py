"""
Tests for the messaging app using Django TestCase
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.messaging.models import Thread, Message

User = get_user_model()


class TestThreadModel(TestCase):
    """Test the Thread model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            email='test2@example.com',
            username='testuser2',
            password='testpass123'
        )
    
    def test_thread_creation(self):
        """Test creating a thread between two users"""
        thread = Thread.objects.create(
            sender=self.user,
            recipient=self.user2,
            subject='Property Inquiry'
        )
        self.assertEqual(thread.sender, self.user)
        self.assertEqual(thread.recipient, self.user2)
        self.assertEqual(thread.subject, 'Property Inquiry')
        self.assertTrue(thread.is_active)
        self.assertFalse(thread.is_pinned_by_sender)
        self.assertFalse(thread.is_pinned_by_recipient)
        self.assertEqual(str(thread), f"{self.user.username} → {self.user2.username}: Property Inquiry")
    
    def test_thread_str_no_subject(self):
        """Test thread string representation without subject"""
        thread = Thread.objects.create(sender=self.user, recipient=self.user2)
        self.assertEqual(str(thread), f"{self.user.username} → {self.user2.username}: No subject")
    
    def test_thread_ordering(self):
        """Test threads are ordered by updated_at descending"""
        thread1 = Thread.objects.create(sender=self.user, recipient=self.user2)
        thread2 = Thread.objects.create(sender=self.user2, recipient=self.user)
        
        # Update thread1 to make it newer
        thread1.save()
        
        threads = list(Thread.objects.all())
        # Verify they are ordered by updated_at descending
        for i in range(len(threads) - 1):
            self.assertGreaterEqual(threads[i].updated_at, threads[i+1].updated_at)
    
    def test_is_saved_messages(self):
        """Test is_saved_messages method"""
        thread = Thread.objects.create(sender=self.user, recipient=self.user)
        self.assertTrue(thread.is_saved_messages())
        
        thread2 = Thread.objects.create(sender=self.user, recipient=self.user2)
        self.assertFalse(thread2.is_saved_messages())
    
    def test_is_pinned_by(self):
        """Test is_pinned_by method"""
        thread = Thread.objects.create(
            sender=self.user,
            recipient=self.user2,
            is_pinned_by_sender=True
        )
        
        self.assertTrue(thread.is_pinned_by(self.user))
        self.assertFalse(thread.is_pinned_by(self.user2))
        
        # Test pinning by recipient
        thread.is_pinned_by_recipient = True
        thread.save()
        
        self.assertTrue(thread.is_pinned_by(self.user2))
    
    def test_toggle_pin(self):
        """Test toggle_pin method"""
        thread = Thread.objects.create(sender=self.user, recipient=self.user2)
        
        # Toggle pin for sender
        result = thread.toggle_pin(self.user)
        self.assertTrue(result)
        self.assertTrue(thread.is_pinned_by_sender)
        
        # Toggle again
        result = thread.toggle_pin(self.user)
        self.assertFalse(result)
        self.assertFalse(thread.is_pinned_by_sender)
        
        # Toggle pin for recipient
        result = thread.toggle_pin(self.user2)
        self.assertTrue(result)
        self.assertTrue(thread.is_pinned_by_recipient)
    
    def test_get_last_message(self):
        """Test get_last_message method"""
        thread = Thread.objects.create(sender=self.user, recipient=self.user2)
        
        # No messages yet
        self.assertIsNone(thread.get_last_message())
        
        # Add messages
        msg1 = Message.objects.create(
            thread=thread,
            sender=self.user,
            content='First message'
        )
        msg2 = Message.objects.create(
            thread=thread,
            sender=self.user2,
            content='Second message'
        )
        
        self.assertEqual(thread.get_last_message(), msg2)
    
    def test_get_unread_count(self):
        """Test get_unread_count method"""
        thread = Thread.objects.create(sender=self.user, recipient=self.user2)
        
        # No messages
        self.assertEqual(thread.get_unread_count(self.user), 0)
        self.assertEqual(thread.get_unread_count(self.user2), 0)
        
        # Add messages from user2 to user
        Message.objects.create(
            thread=thread,
            sender=self.user2,
            content='Message 1',
            is_read=False
        )
        Message.objects.create(
            thread=thread,
            sender=self.user2,
            content='Message 2',
            is_read=True
        )
        
        self.assertEqual(thread.get_unread_count(self.user), 1)  # One unread message
        self.assertEqual(thread.get_unread_count(self.user2), 0)  # User2 sent the messages
    
    def test_mark_as_read(self):
        """Test mark_as_read method"""
        thread = Thread.objects.create(sender=self.user, recipient=self.user2)
        
        # Add unread messages
        Message.objects.create(thread=thread, sender=self.user2, content='Unread 1')
        Message.objects.create(thread=thread, sender=self.user2, content='Unread 2')
        Message.objects.create(thread=thread, sender=self.user, content='Sent by user')
        
        # Mark as read for user
        thread.mark_as_read(self.user)
        
        # Check messages are marked as read
        messages = Message.objects.filter(thread=thread).exclude(sender=self.user)
        for msg in messages:
            self.assertTrue(msg.is_read)


class TestMessageModel(TestCase):
    """Test the Message model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            email='test2@example.com',
            username='testuser2',
            password='testpass123'
        )
        self.thread = Thread.objects.create(
            sender=self.user,
            recipient=self.user2,
            subject='Test Thread'
        )
    
    def test_message_creation(self):
        """Test creating a message"""
        message = Message.objects.create(
            thread=self.thread,
            sender=self.user,
            content='Hello, I am interested in this property'
        )
        self.assertEqual(message.thread, self.thread)
        self.assertEqual(message.sender, self.user)
        self.assertEqual(message.content, 'Hello, I am interested in this property')
        self.assertFalse(message.is_read)
        self.assertFalse(message.deleted_for_sender)
        self.assertFalse(message.deleted_for_recipient)
        self.assertIn('Hello, I am interested in this property', str(message))
    
    def test_message_str_long_content(self):
        """Test message string with long content"""
        long_content = 'This is a very long message that should be truncated ' * 3
        message = Message.objects.create(
            thread=self.thread,
            sender=self.user,
            content=long_content
        )
        self.assertTrue(str(message).endswith('...'))
        self.assertLess(len(str(message)), len(long_content))
    
    def test_message_ordering(self):
        """Test messages are ordered by created_at ascending"""
        msg1 = Message.objects.create(thread=self.thread, sender=self.user, content='First')
        msg2 = Message.objects.create(thread=self.thread, sender=self.user2, content='Second')
        msg3 = Message.objects.create(thread=self.thread, sender=self.user, content='Third')
        
        messages = list(Message.objects.all())
        self.assertEqual(messages[0], msg1)
        self.assertEqual(messages[1], msg2)
        self.assertEqual(messages[2], msg3)
    
    def test_mark_as_read(self):
        """Test marking a message as read"""
        message = Message.objects.create(
            thread=self.thread,
            sender=self.user,
            content='Test message'
        )
        
        self.assertFalse(message.is_read)
        self.assertIsNone(message.read_at)
        
        message.mark_as_read()
        
        message.refresh_from_db()
        self.assertTrue(message.is_read)
        self.assertIsNotNone(message.read_at)
    
    def test_is_visible_to(self):
        """Test is_visible_to method"""
        message = Message.objects.create(
            thread=self.thread,
            sender=self.user,
            content='Test message'
        )
        
        # Initially visible to both
        self.assertTrue(message.is_visible_to(self.user))
        self.assertTrue(message.is_visible_to(self.user2))
        
        # Delete for sender
        message.deleted_for_sender = True
        message.save()
        
        self.assertFalse(message.is_visible_to(self.user))
        self.assertTrue(message.is_visible_to(self.user2))
        
        # Delete for recipient
        message.deleted_for_sender = False
        message.deleted_for_recipient = True
        message.save()
        
        self.assertTrue(message.is_visible_to(self.user))
        self.assertFalse(message.is_visible_to(self.user2))
    
    def test_delete_for_user(self):
        """Test delete_for_user method"""
        message = Message.objects.create(
            thread=self.thread,
            sender=self.user,
            content='Test message'
        )
        
        # Delete for sender only
        message.delete_for_user(self.user)
        self.assertTrue(message.deleted_for_sender)
        self.assertFalse(message.deleted_for_recipient)
        
        # Reset and delete for recipient
        message.deleted_for_sender = False
        message.save()
        message.delete_for_user(self.user2)
        self.assertFalse(message.deleted_for_sender)
        self.assertTrue(message.deleted_for_recipient)
        
        # Reset and delete for both (only sender can do this)
        message.deleted_for_sender = False
        message.deleted_for_recipient = False
        message.save()
        message.delete_for_user(self.user, delete_for_both=True)
        self.assertTrue(message.deleted_for_sender)
        self.assertTrue(message.deleted_for_recipient)
    
    def test_save_updates_thread(self):
        """Test saving message updates thread's updated_at"""
        original_updated_at = self.thread.updated_at
        
        # Wait a bit to ensure different timestamp
        import time
        time.sleep(0.01)
        
        Message.objects.create(
            thread=self.thread,
            sender=self.user,
            content='New message'
        )
        
        self.thread.refresh_from_db()
        self.assertGreater(self.thread.updated_at, original_updated_at)


class TestMessagingViews(TestCase):
    """Test the messaging app views"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            email='test2@example.com',
            username='testuser2',
            password='testpass123'
        )
        self.thread = Thread.objects.create(
            sender=self.user,
            recipient=self.user2,
            subject='Test Thread'
        )
    
    def test_inbox_view(self):
        """Test inbox view"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('messaging:inbox')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_thread_detail_view(self):
        """Test thread detail view"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('messaging:thread', kwargs={'pk': self.thread.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_thread_detail_view_nonexistent(self):
        """Test thread detail view for non-existent thread"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('messaging:thread', kwargs={'pk': 99999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
    
    def test_send_message_view(self):
        """Test sending a message"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('messaging:compose')
        data = {
            'recipient': self.user2.pk,
            'subject': 'New Inquiry',
            'content': 'I am interested in your property'
        }
        response = self.client.post(url, data)
        
        self.assertTrue(Thread.objects.filter(sender=self.user, recipient=self.user2).exists())
        thread = Thread.objects.get(sender=self.user, recipient=self.user2)
        self.assertTrue(Message.objects.filter(thread=thread, sender=self.user).exists())
    
    def test_reply_to_thread(self):
        """Test replying to a thread"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('messaging:send_message', kwargs={'thread_id': self.thread.pk})
        data = {
            'content': 'Thank you for your message'
        }
        response = self.client.post(url, data)
        
        self.assertTrue(Message.objects.filter(
            thread=self.thread,
            sender=self.user,
            content='Thank you for your message'
        ).exists())
    
    def test_delete_thread(self):
        """Test deleting a thread"""
        self.client.login(username=self.user.email, password='testpass123')
        
        Message.objects.create(
            thread=self.thread,
            sender=self.user2,
            content='Test message'
        )
        
        url = reverse('messaging:delete_thread', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url)
        
        self.thread.refresh_from_db()
        self.assertFalse(self.thread.is_active)
    
    def test_pin_thread(self):
        """Test pinning a thread"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('messaging:toggle_pin', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url)
        
        self.thread.refresh_from_db()
        self.assertTrue(self.thread.is_pinned_by_sender)
    
    def test_mark_thread_as_read(self):
        """Test marking thread as read"""
        # Add unread message
        Message.objects.create(
            thread=self.thread,
            sender=self.user2,
            content='Unread message',
            is_read=False
        )
        
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('messaging:mark_read', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url)
        
        # Check all messages are read
        messages = Message.objects.filter(thread=self.thread).exclude(sender=self.user)
        for msg in messages:
            self.assertTrue(msg.is_read)
    
    def test_new_thread_notification(self):
        """Test new thread creation"""
        # Create a third user to ensure a new thread is created
        user3 = User.objects.create_user(
            email='test3@example.com',
            username='testuser3',
            password='testpass123'
        )
        
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('messaging:compose')
        data = {
            'recipient': user3.pk,
            'content': 'Test content'
        }
        response = self.client.post(url, data, follow=True)
        
        # Check a thread was created with the new user (subject is empty by design)
        thread = Thread.objects.filter(
            sender=self.user,
            recipient=user3
        ).first()
        
        self.assertIsNotNone(thread, "No thread found between user and user3")
        # Subject is empty by design in the current implementation
        self.assertEqual(thread.subject, '')
        
        # Check that a message was created in the thread
        message = Message.objects.filter(
            thread=thread,
            sender=self.user,
            content='Test content'
        ).first()
        self.assertIsNotNone(message, "No message created in thread")
        
        # Regular messages don't create notifications, only property inquiries do
        # So we verify no notification was created
        from apps.notifications.models import Notification
        notification_count = Notification.objects.filter(
            user=user3,
            notification_type='message'
        ).count()
        self.assertEqual(notification_count, 0, "Unexpected notification created for regular message")
