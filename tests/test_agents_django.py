"""
Tests for the agents app using Django TestCase
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.agents.models import Agency, AgentProfile

User = get_user_model()


class TestAgencyModel(TestCase):
    """Test the Agency model"""
    
    def setUp(self):
        """Set up test data"""
        self.agency1 = Agency.objects.create(
            name='A Agency',
            address='Address A',
            phone='1111111111',
            email='a@agency.com'
        )
        self.agency2 = Agency.objects.create(
            name='B Agency',
            address='Address B',
            phone='2222222222',
            email='b@agency.com'
        )
    
    def test_agency_creation(self):
        """Test creating an agency"""
        agency = Agency.objects.create(
            name='Test Agency',
            description='Test description',
            address='123 Test St',
            phone='1234567890',
            email='info@testagency.com',
            website='https://testagency.com',
            license_number='AG12345',
            established_year=2000
        )
        self.assertEqual(agency.name, 'Test Agency')
        self.assertEqual(agency.email, 'info@testagency.com')
        self.assertTrue(agency.is_active)
        self.assertEqual(str(agency), 'Test Agency')
    
    def test_agency_str(self):
        """Test agency string representation"""
        self.assertEqual(str(self.agency1), 'A Agency')
        self.assertEqual(str(self.agency2), 'B Agency')
    
    def test_agency_ordering(self):
        """Test agencies are ordered by name"""
        agencies = list(Agency.objects.all())
        self.assertEqual(agencies[0].name, 'A Agency')
        self.assertEqual(agencies[1].name, 'B Agency')


class TestAgentProfileModel(TestCase):
    """Test the AgentProfile model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='agent@example.com',
            username='agentuser',
            password='testpass123',
            first_name='Agent',
            last_name='User',
            is_agent=True
        )
        self.agency = Agency.objects.create(
            name='Test Real Estate',
            description='A test real estate agency',
            address='123 Main St',
            phone='1234567890',
            email='info@testrealestate.com',
            website='https://testrealestate.com'
        )
    
    def test_agent_profile_creation(self):
        """Test creating an agent profile"""
        agent_profile = AgentProfile.objects.create(
            user=self.user,
            agency=self.agency,
            license_number='AG123456',
            bio='Experienced real estate agent',
            phone='1234567890',
            years_of_experience=5,
            specialties='Residential, Commercial',
            languages='English, Spanish',
            service_areas=['New York', 'Los Angeles'],
            commission_rate=2.5
        )
        self.assertEqual(agent_profile.user, self.user)
        self.assertEqual(agent_profile.agency, self.agency)
        self.assertEqual(agent_profile.license_number, 'AG123456')
        self.assertEqual(agent_profile.years_of_experience, 5)
        self.assertFalse(agent_profile.is_verified)
        self.assertEqual(agent_profile.average_rating, 0)
        self.assertEqual(str(agent_profile), f"{self.user.get_full_name()} - Agent")
    
    def test_agent_profile_str(self):
        """Test agent profile string representation"""
        agent_profile = AgentProfile.objects.create(user=self.user)
        self.assertEqual(str(agent_profile), f"{self.user.get_full_name()} - Agent")
    
    def test_agent_profile_str_no_full_name(self):
        """Test agent profile string when user has no full name"""
        self.user.first_name = ''
        self.user.last_name = ''
        self.user.save()
        
        agent_profile = AgentProfile.objects.create(user=self.user)
        self.assertEqual(str(agent_profile), f"{self.user.email} - Agent")
    
    def test_get_absolute_url(self):
        """Test get_absolute_url method"""
        agent_profile = AgentProfile.objects.create(user=self.user)
        expected_url = reverse('agents:detail', kwargs={'username': self.user.username})
        self.assertEqual(agent_profile.get_absolute_url(), expected_url)
    
    def test_agent_profile_without_agency(self):
        """Test creating agent profile without agency"""
        agent_profile = AgentProfile.objects.create(
            user=self.user,
            license_number='AG789012'
        )
        self.assertIsNone(agent_profile.agency)
        self.assertEqual(agent_profile.license_number, 'AG789012')
    
    def test_agent_profile_json_fields(self):
        """Test JSON fields work correctly"""
        agent_profile = AgentProfile.objects.create(
            user=self.user,
            verification_documents=['doc1.pdf', 'doc2.jpg'],
            social_links={'twitter': '@agent', 'linkedin': 'agent-profile'},
            service_areas=['Area 1', 'Area 2', 'Area 3']
        )
        
        self.assertEqual(agent_profile.verification_documents, ['doc1.pdf', 'doc2.jpg'])
        self.assertEqual(agent_profile.social_links, {'twitter': '@agent', 'linkedin': 'agent-profile'})
        self.assertEqual(agent_profile.service_areas, ['Area 1', 'Area 2', 'Area 3'])


class TestAgentViews(TestCase):
    """Test the agents app views"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            email='agent@example.com',
            username='agentuser',
            password='testpass123',
            first_name='Agent',
            last_name='User',
            is_agent=True
        )
        self.agency = Agency.objects.create(
            name='Test Real Estate',
            description='A test real estate agency',
            address='123 Main St',
            phone='1234567890',
            email='info@testrealestate.com',
            website='https://testrealestate.com'
        )
    
    def test_agent_list_view(self):
        """Test agent list view"""
        url = reverse('agents:list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_agent_detail_view(self):
        """Test agent detail view"""
        AgentProfile.objects.create(user=self.user, agency=self.agency)
        
        url = reverse('agents:detail', kwargs={'username': self.user.username})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.get_full_name())
    
    def test_agent_detail_view_nonexistent(self):
        """Test agent detail view for non-existent agent"""
        url = reverse('agents:detail', kwargs={'username': 'nonexistent'})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
    
    def test_agent_create_view_post(self):
        """Test agent profile create view POST"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('agents:profile_create')
        data = {
            'agency': self.agency.pk,
            'license_number': 'AG123456',
            'bio': 'I am a great agent',
            'phone': '1234567890',
            'years_of_experience': 3,
            'specialties': 'Residential',
            'languages': 'English',
            'commission_rate': 2.5
        }
        response = self.client.post(url, data)
        
        self.assertTrue(AgentProfile.objects.filter(user=self.user).exists())
        agent_profile = AgentProfile.objects.get(user=self.user)
        self.assertEqual(agent_profile.license_number, 'AG123456')
        self.assertEqual(agent_profile.bio, 'I am a great agent')
    
    def test_agent_update_view(self):
        """Test agent profile update view"""
        agent_profile = AgentProfile.objects.create(
            user=self.user,
            agency=self.agency,
            license_number='OLD123'
        )
        # Create unified profile
        from apps.accounts.models import Profile
        profile = Profile.objects.create(user=self.user)
        
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('accounts:profile')
        data = {
            'agency': self.agency.pk,
            'license_number': 'NEW456',
            'bio': 'Updated bio',
            'phone': '9876543210',
            'years_of_experience': 10,
            'specialties': 'Commercial',
            'languages': 'Spanish',
            'commission_rate': 3.0
        }
        response = self.client.post(url, data)
        
        # Check unified profile was updated
        profile.refresh_from_db()
        self.assertEqual(profile.bio, 'Updated bio')
        
        # Check agent profile was updated
        agent_profile.refresh_from_db()
        self.assertEqual(agent_profile.license_number, 'NEW456')
        self.assertEqual(agent_profile.years_of_experience, 10)
