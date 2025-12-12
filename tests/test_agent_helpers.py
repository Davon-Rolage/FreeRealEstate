from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.templatetags.static import static
from apps.accounts.models import Profile
from apps.agents.models import AgentProfile, Agency
from apps.agents.templatetags.agent_helpers import agent_avatar

User = get_user_model()


class AgentHelpersTemplateTagTests(TestCase):
    """Test cases for agent_helpers template tags"""

    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = Profile.objects.create(user=self.user)

    def test_agent_avatar_user_with_profile_picture(self):
        """Test avatar returns when user has profile picture"""
        # Create a test image
        image = SimpleUploadedFile(
            "test.jpg",
            b"file_content",
            content_type="image/jpeg"
        )
        self.profile.profile_picture = image
        self.profile.save()
        
        result = agent_avatar(self.user)
        self.assertEqual(result, self.profile.profile_picture.url)

    def test_agent_avatar_user_with_agent_profile(self):
        """Test avatar fallback when user has agent profile"""
        # Create agency first
        agency = Agency.objects.create(
            name='Test Agency',
            address='123 Test St',
            phone='123-456-7890',
            email='agency@test.com'
        )
        # Create agent profile for user
        agent_profile = AgentProfile.objects.create(
            user=self.user,
            license_number='TEST123',
            agency=agency
        )
        
        result = agent_avatar(self.user)
        expected_agent_num = agent_profile.id % 16 + 1
        expected = static(f'images/agents/agent{expected_agent_num}.png')
        self.assertEqual(result, expected)

    def test_agent_avatar_user_without_agent_profile(self):
        """Test avatar fallback when user has no agent profile"""
        result = agent_avatar(self.user)
        expected_agent_num = self.user.id % 16 + 1
        expected = static(f'images/agents/agent{expected_agent_num}.png')
        self.assertEqual(result, expected)

    def test_agent_avatar_agent_profile_with_user_profile(self):
        """Test AgentProfile object with user profile picture"""
        # Create agency first
        agency = Agency.objects.create(
            name='Test Agency',
            address='123 Test St',
            phone='123-456-7890',
            email='agency@test.com'
        )
        agent_profile = AgentProfile.objects.create(
            user=self.user,
            license_number='TEST123',
            agency=agency
        )
        
        # Add profile picture to user's profile
        image = SimpleUploadedFile(
            "test.jpg",
            b"file_content",
            content_type="image/jpeg"
        )
        self.profile.profile_picture = image
        self.profile.save()
        
        result = agent_avatar(agent_profile)
        self.assertEqual(result, self.profile.profile_picture.url)

    def test_agent_avatar_agent_profile_legacy_picture(self):
        """Test AgentProfile object with legacy profile_picture field"""
        # Create agency first
        agency = Agency.objects.create(
            name='Test Agency',
            address='123 Test St',
            phone='123-456-7890',
            email='agency@test.com'
        )
        agent_profile = AgentProfile.objects.create(
            user=self.user,
            license_number='TEST123',
            agency=agency
        )
        
        # Since AgentProfile no longer has profile_picture field,
        # this test will fall back to static avatar
        result = agent_avatar(agent_profile)
        expected_agent_num = agent_profile.id % 16 + 1
        expected = static(f'images/agents/agent{expected_agent_num}.png')
        self.assertEqual(result, expected)

    def test_agent_avatar_agent_profile_fallback_to_static(self):
        """Test AgentProfile object falls back to static avatar"""
        # Create agency first
        agency = Agency.objects.create(
            name='Test Agency',
            address='123 Test St',
            phone='123-456-7890',
            email='agency@test.com'
        )
        agent_profile = AgentProfile.objects.create(
            user=self.user,
            license_number='TEST123',
            agency=agency
        )
        
        result = agent_avatar(agent_profile)
        expected_agent_num = agent_profile.id % 16 + 1
        expected = static(f'images/agents/agent{expected_agent_num}.png')
        self.assertEqual(result, expected)

    def test_agent_avatar_handles_exception_gracefully(self):
        """Test that exceptions in profile access are handled gracefully"""
        # Create a mock object that raises an exception when accessing user.profile
        class MockAgentProfile:
            def __init__(self, agent_id):
                self.id = agent_id
                self.user = self
                
            def __getattr__(self, name):
                if name == 'profile':
                    raise AttributeError("Profile access error")
                return super().__getattribute__(name)
        
        mock_agent = MockAgentProfile(123)
        result = agent_avatar(mock_agent)
        expected_agent_num = mock_agent.id % 16 + 1
        expected = static(f'images/agents/agent{expected_agent_num}.png')
        self.assertEqual(result, expected)
