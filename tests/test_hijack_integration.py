from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.messages import get_messages

User = get_user_model()


class HijackIntegrationTest(TestCase):
    """Test django-hijack integration with custom permissions"""
    
    def setUp(self):
        self.client = Client()
        self.superuser = User.objects.create_user(
            username='superuser',
            email='super@test.com',
            password='testpass123',
            is_superuser=True,
            is_staff=True
        )
        self.normal_user = User.objects.create_user(
            username='normaluser',
            email='normal@test.com',
            password='testpass123'
        )
        self.agent_user = User.objects.create_user(
            username='agentuser',
            email='agent@test.com',
            password='testpass123',
            is_agent=True
        )
        self.inactive_user = User.objects.create_user(
            username='inactiveuser',
            email='inactive@test.com',
            password='testpass123',
            is_active=False
        )
    
    def test_superuser_can_access_reincarnate_page(self):
        """Test that superuser can access the reincarnation selection page"""
        self.client.login(username='superuser', password='testpass123')
        response = self.client.get(reverse('accounts:impersonate_select'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reincarnation Portal')
    
    def test_normal_user_cannot_access_reincarnate_page(self):
        """Test that normal users cannot access reincarnation page"""
        self.client.login(username='normaluser', password='testpass123')
        response = self.client.get(reverse('accounts:impersonate_select'))
        self.assertEqual(response.status_code, 403)  # Permission denied
    
    def test_superuser_can_hijack_normal_user(self):
        """Test that superuser can successfully hijack a normal user"""
        self.client.login(username='superuser', password='testpass123')
        response = self.client.post(
            reverse('hijack:acquire'),
            {'user_pk': self.normal_user.pk},
            follow=True
        )
        self.assertEqual(response.status_code, 200)
        # Check that we're now hijacked - the user should be the normal user
        self.assertEqual(response.context['request'].user.username, 'normaluser')
        # Check that hijack_history is in session (indicates hijack worked)
        self.assertIn('hijack_history', self.client.session)
        self.assertTrue(len(self.client.session['hijack_history']) > 0)
    
    def test_superuser_cannot_hijack_superuser(self):
        """Test that superuser cannot hijack another superuser"""
        another_superuser = User.objects.create_user(
            username='super2',
            email='super2@test.com',
            password='testpass123',
            is_superuser=True
        )
        self.client.login(username='superuser', password='testpass123')
        response = self.client.post(
            reverse('hijack:acquire'),
            {'user_pk': another_superuser.pk}
        )
        # Should return 403 Forbidden
        self.assertEqual(response.status_code, 403)
    
    def test_superuser_cannot_hijack_inactive_user(self):
        """Test that superuser cannot hijack inactive users"""
        self.client.login(username='superuser', password='testpass123')
        response = self.client.post(
            reverse('hijack:acquire'),
            {'user_pk': self.inactive_user.pk}
        )
        # Should return 403 Forbidden
        self.assertEqual(response.status_code, 403)
    
    def test_can_release_hijacked_user(self):
        """Test that hijacked user can be released"""
        self.client.login(username='superuser', password='testpass123')
        # First hijack a user
        self.client.post(
            reverse('hijack:acquire'),
            {'user_pk': self.normal_user.pk},
            follow=True
        )
        # Then release
        response = self.client.post(
            reverse('hijack:release'),
            follow=True
        )
        self.assertEqual(response.status_code, 200)
        # Should be back to superuser
        self.assertEqual(response.context['request'].user.username, 'superuser')
    
    def test_reincarnate_button_in_navbar_for_superuser(self):
        """Test that reincarnate button appears in navbar for superuser"""
        self.client.login(username='superuser', password='testpass123')
        response = self.client.get(reverse('listings:index'))
        self.assertContains(response, 'Reincarnate')
    
    def test_reincarnate_button_not_in_navbar_for_normal_user(self):
        """Test that reincarnate button doesn't appear for normal users"""
        self.client.login(username='normaluser', password='testpass123')
        response = self.client.get(reverse('listings:index'))
        self.assertNotContains(response, 'Reincarnate')
