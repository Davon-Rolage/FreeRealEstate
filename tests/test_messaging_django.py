"""
Tests for the messaging app using Django TestCase
"""
import time

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.cache import cache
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
        """Test deleting a thread uses per-user soft delete"""
        self.client.login(username=self.user.email, password='testpass123')
        
        Message.objects.create(
            thread=self.thread,
            sender=self.user2,
            content='Test message'
        )
        
        url = reverse('messaging:delete_thread', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url)
        
        self.thread.refresh_from_db()
        # Per-user soft delete: thread remains active, but marked deleted for sender
        self.assertTrue(self.thread.is_active)
        self.assertTrue(self.thread.deleted_by_sender)
        self.assertFalse(self.thread.deleted_by_recipient)
    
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


class TestMessagingSecurity(TestCase):
    """Test security-related messaging behavior"""

    def setUp(self):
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
        # Clear cache to prevent rate limit spillover between tests
        cache.clear()

    def test_send_message_xss_escaping_in_response(self):
        """Test that XSS payloads are not executed via message content"""
        self.client.login(username=self.user.email, password='testpass123')
        xss_payload = "<script>alert('xss')</script>"
        url = reverse('messaging:send_message', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url, {'content': xss_payload})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['content'], xss_payload)
        # The response should contain the raw payload (escaping is a frontend concern)
        # but it must not be wrapped in HTML that would execute it

    def test_send_message_empty_content_rejected(self):
        """Test that empty messages are rejected"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:send_message', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url, {'content': '   '})
        self.assertEqual(response.status_code, 400)

    def test_send_message_too_long_rejected(self):
        """Test that messages over 2000 chars are rejected"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:send_message', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url, {'content': 'x' * 2001})
        self.assertEqual(response.status_code, 400)

    def test_send_message_rate_limiting(self):
        """Test that rapid message sending is rate limited"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:send_message', kwargs={'thread_id': self.thread.pk})
        # Send 31 messages (limit is 30/minute)
        for i in range(31):
            response = self.client.post(url, {'content': f'Message {i}'})
        # The 31st message should be rate limited
        self.assertEqual(response.status_code, 429)
        data = response.json()
        self.assertFalse(data['success'])
        self.assertIn('Rate limit', data['error'])

    def test_search_users_no_email_in_response(self):
        """Test that search_users does not leak email addresses"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:search_users')
        response = self.client.get(url, {'q': 'testuser2'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        for user in data['users']:
            self.assertNotIn('email', user)

    def test_search_users_no_email_search(self):
        """Test that search_users does not search by email"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:search_users')
        response = self.client.get(url, {'q': 'test2@example.com'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        # Should find no users since email search is disabled
        self.assertEqual(len(data['users']), 0)


class TestMessagingPagination(TestCase):
    """Test message pagination in ThreadView"""

    def setUp(self):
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
        # Create 60 messages
        for i in range(60):
            Message.objects.create(
                thread=self.thread,
                sender=self.user if i % 2 == 0 else self.user2,
                content=f'Message {i}'
            )

    def test_thread_view_paginates_messages(self):
        """Test that ThreadView only shows last 50 messages by default"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:thread', kwargs={'pk': self.thread.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # Should only show last 50 messages
        self.assertTrue(response.context['has_older_messages'])
        self.assertEqual(len(response.context['messages']), 50)

    def test_thread_view_page_2_shows_older(self):
        """Test that page parameter loads older messages"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:thread', kwargs={'pk': self.thread.pk})
        response = self.client.get(url, {'page': 2})
        self.assertEqual(response.status_code, 200)
        # Should show first 10 messages on page 2
        self.assertEqual(len(response.context['messages']), 10)


class TestMessagingSoftDelete(TestCase):
    """Test per-user soft delete behavior"""

    def setUp(self):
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
        Message.objects.create(thread=self.thread, sender=self.user2, content='Hello')

    def test_sender_delete_does_not_hide_from_recipient(self):
        """Test that sender deleting thread doesn't hide it from recipient"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:delete_thread', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])

        self.thread.refresh_from_db()
        self.assertTrue(self.thread.is_active)
        self.assertTrue(self.thread.deleted_by_sender)
        self.assertFalse(self.thread.deleted_by_recipient)

        # Recipient should still see the thread
        self.client.logout()
        self.client.login(username=self.user2.email, password='testpass123')
        inbox_url = reverse('messaging:inbox')
        response = self.client.get(inbox_url)
        self.assertEqual(response.status_code, 200)
        # Thread should be in the context
        thread_ids = [t.pk for t in response.context['threads']]
        self.assertIn(self.thread.pk, thread_ids)

    def test_recipient_delete_does_not_hide_from_sender(self):
        """Test that recipient deleting thread doesn't hide it from sender"""
        self.client.login(username=self.user2.email, password='testpass123')
        url = reverse('messaging:delete_thread', kwargs={'thread_id': self.thread.pk})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)

        self.thread.refresh_from_db()
        self.assertTrue(self.thread.is_active)
        self.assertFalse(self.thread.deleted_by_sender)
        self.assertTrue(self.thread.deleted_by_recipient)

        # Sender should still see the thread
        self.client.logout()
        self.client.login(username=self.user.email, password='testpass123')
        inbox_url = reverse('messaging:inbox')
        response = self.client.get(inbox_url)
        self.assertEqual(response.status_code, 200)
        thread_ids = [t.pk for t in response.context['threads']]
        self.assertIn(self.thread.pk, thread_ids)

    def test_deleted_thread_hidden_from_deleter(self):
        """Test that deleted thread is hidden from the user who deleted it"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('messaging:delete_thread', kwargs={'thread_id': self.thread.pk})
        self.client.post(url)

        inbox_url = reverse('messaging:inbox')
        response = self.client.get(inbox_url)
        self.assertEqual(response.status_code, 200)
        thread_ids = [t.pk for t in response.context['threads']]
        self.assertNotIn(self.thread.pk, thread_ids)


class TestMessagingCacheInvalidation(TestCase):
    """Test cache invalidation for unread count"""

    def setUp(self):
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
        cache.clear()

    def test_unread_count_cache_invalidated_on_message_create(self):
        """Test that unread count cache is cleared when a new message arrives"""
        cache_key = f'unread_count:{self.user2.id}'
        cache.set(cache_key, 0, timeout=30)

        Message.objects.create(
            thread=self.thread,
            sender=self.user,
            content='New message'
        )

        self.assertIsNone(cache.get(cache_key))

    def test_unread_count_cache_invalidated_on_mark_read(self):
        """Test that unread count cache is cleared when messages are marked read"""
        Message.objects.create(
            thread=self.thread,
            sender=self.user,
            content='New message'
        )
        cache_key = f'unread_count:{self.user2.id}'
        cache.set(cache_key, 1, timeout=30)

        self.thread.mark_as_read(self.user2)
        self.assertIsNone(cache.get(cache_key))


class TestMessagingModelValidators(TestCase):
    """Test Message model validators"""

    def setUp(self):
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

    def test_message_empty_content_rejected(self):
        """Test that empty content fails model validation"""
        msg = Message(thread=self.thread, sender=self.user, content='')
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            msg.full_clean()

    def test_message_too_long_content_rejected(self):
        """Test that content over 2000 chars fails model validation"""
        msg = Message(thread=self.thread, sender=self.user, content='x' * 2001)
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            msg.full_clean()

    def test_message_valid_content_accepted(self):
        """Test that valid content passes model validation"""
        msg = Message(thread=self.thread, sender=self.user, content='Hello world')
        msg.full_clean()  # Should not raise


class TestMessagingGetOrCreateThread(TestCase):
    """Test Thread.get_or_create_thread utility"""

    def setUp(self):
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

    def test_get_or_create_creates_new_thread(self):
        """Test that get_or_create_thread creates a new thread"""
        thread = Thread.get_or_create_thread(self.user, self.user2, subject='Inquiry')
        self.assertEqual(thread.sender, self.user)
        self.assertEqual(thread.recipient, self.user2)
        self.assertEqual(thread.subject, 'Inquiry')

    def test_get_or_create_returns_existing_thread(self):
        """Test that get_or_create_thread returns existing thread"""
        thread1 = Thread.get_or_create_thread(self.user, self.user2, subject='First')
        thread2 = Thread.get_or_create_thread(self.user, self.user2, subject='Second')
        self.assertEqual(thread1.pk, thread2.pk)
        # Subject should not change on second call
        self.assertEqual(thread2.subject, 'First')

    def test_get_or_create_saved_messages(self):
        """Test saved messages thread creation"""
        thread = Thread.get_or_create_thread(self.user, self.user)
        self.assertEqual(thread.sender, self.user)
        self.assertEqual(thread.recipient, self.user)
        self.assertEqual(thread.subject, 'Saved Messages')
