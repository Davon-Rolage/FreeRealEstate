"""
Simplified tests for agents views to improve coverage
"""
import json
from django.test import TestCase, TransactionTestCase
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.urls import reverse
from django.test import Client
from unittest.mock import patch, MagicMock
from rest_framework.authtoken.models import Token
from apps.agents.views import (
    token_required, AgentListView, AgentDetailView, 
    AgentCreateView, AgencyListView
)
from apps.agents.models import Agency, AgentProfile
from apps.listings.models import Listing, PropertyType, Availability
from tests.factories import UserFactory, AgentUserFactory, SuperUserFactory

User = get_user_model()


class TokenRequiredDecoratorTest(TestCase):
    """Test the token_required decorator"""
    
    def setUp(self):
        self.factory = self._factory = type('Factory', (), {
            'get': lambda self, path: type('Request', (), {'META': {}})()
        })()
        self.user = UserFactory()
        self.token = Token.objects.create(user=self.user)
    
    def test_token_required_valid_token(self):
        """Test decorator with valid token"""
        @token_required
        def test_view(request):
            return {'status': 'success'}
        
        request = self.factory.get('/api/test/')
        request.META['HTTP_AUTHORIZATION'] = f'Token {self.token.key}'
        
        response = test_view(request)
        self.assertEqual(response['status'], 'success')
        self.assertEqual(request.user, self.user)
    
    def test_token_required_invalid_token(self):
        """Test decorator with invalid token"""
        @token_required
        def test_view(request):
            return {'status': 'success'}
        
        request = self.factory.get('/api/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Token invalidtoken'
        
        response = test_view(request)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(json.loads(response.content)['error'], 'Invalid token')
    
    def test_token_required_no_header(self):
        """Test decorator without Authorization header"""
        @token_required
        def test_view(request):
            return {'status': 'success'}
        
        request = self.factory.get('/api/test/')
        
        response = test_view(request)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(json.loads(response.content)['error'], 'Authentication required')


class AgentListViewTest(TestCase):
    """Test the agent list view"""
    
    def setUp(self):
        self.client = Client()
        # Create a simple verified agent
        self.user = UserFactory(
            first_name='John',
            last_name='Doe',
            email='john@example.com',
            is_agent=True,
            is_verified=True
        )
        self.agent_profile = AgentProfile.objects.create(
            user=self.user,
            bio='Test bio',
            is_verified=True
        )
    
    def test_get_queryset_basic(self):
        """Test basic queryset filtering"""
        response = self.client.get(reverse('agents:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
    
    def test_get_queryset_search(self):
        """Test search functionality"""
        response = self.client.get(reverse('agents:list'), {'search': 'John'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
    
    def test_get_context_data(self):
        """Test context data"""
        response = self.client.get(reverse('agents:list'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('agents', response.context)


class AgentDetailViewTest(TestCase):
    """Test the agent detail view"""
    
    def setUp(self):
        self.client = Client()
        # Create a simple agent
        self.user = UserFactory(
            username='johndoe',
            first_name='John',
            last_name='Doe',
            is_agent=True,
            is_verified=True
        )
        self.agent_profile = AgentProfile.objects.create(
            user=self.user,
            bio='Test bio',
            is_verified=True
        )
    
    def test_get_agent_detail(self):
        """Test getting agent detail page"""
        response = self.client.get(reverse('agents:detail', kwargs={'username': 'johndoe'}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
        self.assertContains(response, 'Test bio')
    
    def test_get_queryset(self):
        """Test queryset filtering"""
        view = AgentDetailView()
        queryset = view.get_queryset()
        # Should only include active agents
        self.assertIn(self.agent_profile, queryset)
    
    def test_get_context_data(self):
        """Test context data"""
        response = self.client.get(reverse('agents:detail', kwargs={'username': 'johndoe'}))
        self.assertEqual(response.status_code, 200)
        self.assertIn('agent', response.context)
        self.assertIn('total_listings', response.context)


class AgentCreateViewTest(TestCase):
    """Test the agent create view"""
    
    def setUp(self):
        self.client = Client()
        self.user = UserFactory()
        self.agency = Agency.objects.create(
            name="Test Agency",
            is_active=True
        )
    
    def test_dispatch_no_agent_profile(self):
        """Test dispatch when user has no agent profile"""
        self.client.force_login(self.user)
        response = self.client.get(reverse('agents:profile_create'))
        self.assertEqual(response.status_code, 200)
    
    def test_get_context_data(self):
        """Test context data includes active agencies"""
        self.client.force_login(self.user)
        response = self.client.get(reverse('agents:profile_create'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('agency_list', response.context)
        self.assertIn(self.agency.name, response.context['agency_list'])
    
    def test_form_valid(self):
        """Test form valid processing"""
        self.client.force_login(self.user)
        
        form_data = {
            'agency_name': self.agency.name,
            'license_number': '12345',
            'bio': 'Test bio',
            'phone': '123-456-7890',
            'specialties': 'Test',
            'languages': 'English'
        }
        
        response = self.client.post(reverse('agents:profile_create'), data=form_data)
        
        # Should redirect after successful creation
        self.assertEqual(response.status_code, 302)
        
        # User should be marked as agent
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_agent)
        
        # Agent profile should be created
        self.assertTrue(hasattr(self.user, 'agent_profile'))
