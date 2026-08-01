"""
Tests for agent verification system
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from unittest.mock import patch
import tempfile
import shutil
import os

from apps.agents.models import (
    AgentProfile, 
    Agency, 
    AgentVerificationRequest, 
    VerificationDocument
)

User = get_user_model()


class TestAgentVerificationModel(TestCase):
    """Test the AgentVerificationRequest model"""
    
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
            address='123 Main St',
            phone='1234567890',
            email='info@testrealestate.com'
        )
        self.agent_profile = AgentProfile.objects.create(
            user=self.user,
            agency=self.agency,
            license_number='AG123456'
        )
        self.verification_request = AgentVerificationRequest.objects.create(
            agent_profile=self.agent_profile,
            status=AgentVerificationRequest.Status.PENDING
        )
        self.moderator = User.objects.create_user(
            email='moderator@example.com',
            username='moderator',
            password='testpass123',
            is_staff=True
        )
    
    def test_verification_request_not_auto_created(self):
        """Test that verification request is NOT auto-created with agent profile"""
        new_user = User.objects.create_user(
            email='newagent@example.com',
            username='newagent',
            password='testpass123',
            is_agent=True
        )
        new_profile = AgentProfile.objects.create(user=new_user)
        
        # Verification request should NOT be auto-created
        self.assertFalse(
            AgentVerificationRequest.objects.filter(
                agent_profile=new_profile
            ).exists()
        )
    
    def test_verification_request_str(self):
        """Test string representation"""
        expected = f"Verification request for Agent User"
        self.assertEqual(str(self.verification_request), expected)
    
    def test_verification_request_str_no_full_name(self):
        """Test string representation when user has no full name"""
        self.user.first_name = ''
        self.user.last_name = ''
        self.user.save()
        
        self.verification_request.refresh_from_db()
        expected = f"Verification request for agent@example.com"
        self.assertEqual(str(self.verification_request), expected)
    
    def test_approve_verification(self):
        """Test approving a verification request"""
        # Initially not verified
        self.assertFalse(self.agent_profile.is_verified)
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.PENDING)
        
        # Approve the request
        self.verification_request.approve(self.moderator)
        
        # Check updated state
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.APPROVED)
        self.assertEqual(self.verification_request.reviewed_by, self.moderator)
        self.assertIsNotNone(self.verification_request.reviewed_at)
        
        # Agent profile should be verified
        self.agent_profile.refresh_from_db()
        self.assertTrue(self.agent_profile.is_verified)
    
    def test_reject_verification(self):
        """Test rejecting a verification request"""
        reason = "Invalid license number"
        
        # Reject the request
        self.verification_request.reject(self.moderator, reason)
        
        # Check updated state
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.REJECTED)
        self.assertEqual(self.verification_request.reviewed_by, self.moderator)
        self.assertEqual(self.verification_request.rejection_reason, reason)
        self.assertIsNotNone(self.verification_request.reviewed_at)
        
        # Agent profile should not be verified
        self.agent_profile.refresh_from_db()
        self.assertFalse(self.agent_profile.is_verified)
    
    def test_resubmit_verification(self):
        """Test resubmitting a rejected verification request"""
        # First reject it
        self.verification_request.reject(self.moderator, "Invalid documents")
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.REJECTED)
        
        # Now resubmit
        notes = "Updated documents with valid license"
        self.verification_request.resubmit(notes)
        
        # Check updated state
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.RESUBMITTED)
        self.assertEqual(self.verification_request.notes, notes)
        self.assertIsNotNone(self.verification_request.resubmitted_at)
        self.assertIsNone(self.verification_request.reviewed_at)
        self.assertIsNone(self.verification_request.reviewed_by)
        self.assertEqual(self.verification_request.rejection_reason, '')
    
    def test_verification_request_ordering(self):
        """Test that verification requests are ordered by submitted_at desc"""
        # Create multiple agents with verification requests
        for i in range(3):
            user = User.objects.create_user(
                email=f'agent{i}@example.com',
                username=f'agent{i}',
                password='testpass123',
                is_agent=True
            )
            profile = AgentProfile.objects.create(user=user)
            AgentVerificationRequest.objects.create(
                agent_profile=profile,
                status=AgentVerificationRequest.Status.PENDING
            )
        
        requests = list(AgentVerificationRequest.objects.all())
        
        # Should be ordered by submitted_at descending
        for i in range(len(requests) - 1):
            self.assertGreaterEqual(
                requests[i].submitted_at,
                requests[i + 1].submitted_at
            )


class TestVerificationDocument(TestCase):
    """Test the VerificationDocument model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='agent@example.com',
            username='agentuser',
            password='testpass123',
            is_agent=True
        )
        self.agent_profile = AgentProfile.objects.create(user=self.user)
        self.verification_request = AgentVerificationRequest.objects.create(
            agent_profile=self.agent_profile,
            status=AgentVerificationRequest.Status.PENDING
        )
    
    def test_document_creation(self):
        """Test creating a verification document"""
        # Create a mock file
        file = SimpleUploadedFile(
            "test_document.pdf",
            b"file_content",
            content_type="application/pdf"
        )
        
        document = VerificationDocument.objects.create(
            verification_request=self.verification_request,
            file=file,
            filename="test_document.pdf",
            file_type="pdf"
        )
        
        self.assertEqual(document.verification_request, self.verification_request)
        self.assertEqual(document.filename, "test_document.pdf")
        self.assertEqual(document.file_type, "pdf")
        self.assertFalse(document.is_image)
        self.assertTrue(document.is_pdf)
    
    def test_document_is_image(self):
        """Test is_image property for different file types"""
        image_types = ['jpg', 'jpeg', 'png', 'gif', 'webp']
        
        for file_type in image_types:
            document = VerificationDocument(
                verification_request=self.verification_request,
                file_type=file_type
            )
            self.assertTrue(document.is_image, f"{file_type} should be detected as image")
    
    def test_document_is_pdf(self):
        """Test is_pdf property"""
        # Test PDF
        document = VerificationDocument(
            verification_request=self.verification_request,
            file_type='pdf'
        )
        self.assertTrue(document.is_pdf)
        
        # Test non-PDF
        document = VerificationDocument(
            verification_request=self.verification_request,
            file_type='jpg'
        )
        self.assertFalse(document.is_pdf)
    
    def test_document_str(self):
        """Test document string representation"""
        document = VerificationDocument(
            verification_request=self.verification_request,
            filename="license.pdf",
            file_type="pdf"
        )
        expected = "license.pdf - agent@example.com"
        self.assertEqual(str(document), expected)


class TestVerificationViews(TestCase):
    """Test verification views"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        
        # Create agent
        self.agent_user = User.objects.create_user(
            email='agent@example.com',
            username='agentuser',
            password='testpass123',
            first_name='Agent',
            last_name='User',
            is_agent=True
        )
        self.agent_profile = AgentProfile.objects.create(user=self.agent_user)
        self.verification_request = AgentVerificationRequest.objects.create(
            agent_profile=self.agent_profile,
            status=AgentVerificationRequest.Status.CANCELLED
        )
        
        # Create moderator
        self.moderator_user = User.objects.create_user(
            email='moderator@example.com',
            username='moderator',
            password='testpass123',
            is_staff=True
        )
        
        # Create moderator group and permissions
        self.moderator_group = Group.objects.create(name='agency_moderators')
        
        # Add verification permissions
        view_perm = Permission.objects.get(
            codename='view_agentverificationrequest',
            content_type__app_label='agents'
        )
        change_perm = Permission.objects.get(
            codename='change_agentverificationrequest',
            content_type__app_label='agents'
        )
        
        self.moderator_group.permissions.add(view_perm, change_perm)
        self.moderator_user.groups.add(self.moderator_group)
    
    def test_verification_list_view_requires_permission(self):
        """Test that verification list requires proper permissions"""
        # Test without login (raise_exception=True -> 403 for everyone without permission)
        url = reverse('agents:verification_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)  # Forbidden
        
        # Test logged in as agent (no permission)
        self.client.login(username=self.agent_user.email, password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)  # Forbidden
        
        # Test as moderator (with permission)
        self.client.login(username=self.moderator_user.email, password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_verification_list_view_filtering(self):
        """Test verification list filtering"""
        self.client.login(username=self.moderator_user.email, password='testpass123')
        
        # Approve one request
        self.verification_request.approve(self.moderator_user)
        
        # Create another pending request
        new_user = User.objects.create_user(
            email='agent2@example.com',
            username='agent2',
            password='testpass123',
            is_agent=True
        )
        new_profile = AgentProfile.objects.create(user=new_user)
        new_request = AgentVerificationRequest.objects.create(
            agent_profile=new_profile,
            status=AgentVerificationRequest.Status.PENDING
        )
        
        # Test status filter
        url = reverse('agents:verification_list')
        response = self.client.get(url, {'status': 'pending'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['requests']), 1)
        self.assertEqual(response.context['requests'][0], new_request)
        
        # Test search filter
        response = self.client.get(url, {'search': 'agent2'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['requests']), 1)
    
    def test_verification_detail_view(self):
        """Test verification detail view"""
        self.client.login(username=self.moderator_user.email, password='testpass123')
        
        url = reverse('agents:verification_detail', kwargs={'pk': self.verification_request.pk})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['verification_request'], self.verification_request)
        self.assertContains(response, 'Agent User')
    
    def test_verification_approval(self):
        """Test approving verification through view"""
        self.client.login(username=self.moderator_user.email, password='testpass123')
        
        url = reverse('agents:verification_detail', kwargs={'pk': self.verification_request.pk})
        data = {
            'action': 'approve',
            'rejection_reason': ''
        }
        
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)  # Redirect after success
        
        # Check verification was approved
        self.verification_request.refresh_from_db()
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.APPROVED)
        
        # Check agent is verified
        self.agent_profile.refresh_from_db()
        self.assertTrue(self.agent_profile.is_verified)
    
    def test_verification_rejection(self):
        """Test rejecting verification through view"""
        self.client.login(username=self.moderator_user.email, password='testpass123')
        
        url = reverse('agents:verification_detail', kwargs={'pk': self.verification_request.pk})
        data = {
            'action': 'reject',
            'rejection_reason': 'Invalid license'
        }
        
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)  # Redirect after success
        
        # Check verification was rejected
        self.verification_request.refresh_from_db()
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.REJECTED)
        self.assertEqual(self.verification_request.rejection_reason, 'Invalid license')
    
    def test_reject_without_reason_fails(self):
        """Test that rejection without reason fails"""
        self.client.login(username=self.moderator_user.email, password='testpass123')
        
        url = reverse('agents:verification_detail', kwargs={'pk': self.verification_request.pk})
        data = {
            'action': 'reject',
            'rejection_reason': ''
        }
        
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)  # Form is redisplayed
        self.assertFormError(response.context['form'], 'rejection_reason', 'This field is required.')
    
    @patch('django.contrib.auth.models.Group.objects.get')
    def test_submit_verification_request(self, mock_group_get):
        """Test submitting verification request"""
        # Mock the moderators group
        mock_group_get.return_value = self.moderator_group
        
        self.client.login(username=self.agent_user.email, password='testpass123')
        
        url = reverse('agents:submit_verification')
        data = {
            'agency_name': 'Test Agency',
            'confirm_new_agency': 'true',
            'license_number': 'AG123456',
            'bio': 'Experienced agent',
            'phone': '123-456-7890',
            'specialties': 'Residential, Commercial',
            'languages': 'English, Thai',
            'notes': 'Please verify my license'
        }
        
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        
        # Check request status
        self.verification_request.refresh_from_db()
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.PENDING)
        self.assertEqual(self.verification_request.notes, 'Please verify my license')
    
    def test_submit_already_verified_fails(self):
        """Test that already verified agent cannot submit again"""
        # Approve the agent first
        self.verification_request.approve(self.moderator_user)
        
        self.client.login(username=self.agent_user.email, password='testpass123')
        
        url = reverse('agents:submit_verification')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 302)  # Redirect
        messages = list(response.wsgi_request._messages)
        self.assertEqual(str(messages[0]), 'Your account is already verified.')
    
    @patch('django.contrib.auth.models.Group.objects.get')
    def test_resubmit_verification_request(self, mock_group_get):
        """Test resubmitting verification request"""
        # Mock the moderators group
        mock_group_get.return_value = self.moderator_group
        
        # First reject the request
        self.verification_request.reject(self.moderator_user, 'Invalid docs')
        
        self.client.login(username=self.agent_user.email, password='testpass123')
        
        url = reverse('agents:verification_resubmit')
        data = {
            'agency_name': 'Test Agency',
            'confirm_new_agency': 'true',
            'license_number': 'AG999999',
            'bio': 'Updated bio',
            'phone': '123-456-7890',
            'specialties': 'Residential, Commercial',
            'languages': 'English, Thai',
            'notes': 'Fixed the issues'
        }
        
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        
        # Check request was resubmitted
        self.verification_request.refresh_from_db()
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.RESUBMITTED)
        self.assertEqual(self.verification_request.notes, 'Fixed the issues')
        
        # Check agent profile was updated
        self.agent_profile.refresh_from_db()
        self.assertEqual(self.agent_profile.license_number, 'AG999999')
    
    def test_resubmit_non_rejected_fails(self):
        """Test that only rejected requests can be resubmitted"""
        self.client.login(username=self.agent_user.email, password='testpass123')
        
        url = reverse('agents:verification_resubmit')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 302)  # Redirect
        messages = list(response.wsgi_request._messages)
        self.assertEqual(
            str(messages[0]), 
            'You can only resubmit rejected verification requests.'
        )
    
    def test_cancel_verification_request(self):
        """Test cancelling verification request"""
        self.client.login(username=self.agent_user.email, password='testpass123')
        
        url = reverse('agents:verification_cancel', kwargs={'pk': self.verification_request.pk})
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, 302)
        
        # Check request was cancelled
        self.verification_request.refresh_from_db()
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.CANCELLED)
    
    def test_cancel_reviewed_request_fails(self):
        """Test that reviewed requests cannot be cancelled"""
        # Approve the request first
        self.verification_request.approve(self.moderator_user)
        
        self.client.login(username=self.agent_user.email, password='testpass123')

        url = reverse('agents:verification_cancel', kwargs={'pk': self.verification_request.pk})
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, 302)
        messages = list(response.wsgi_request._messages)
        self.assertEqual(
            str(messages[0]),
            'You cannot cancel a request that has been reviewed.'
        )
    
    def test_non_agent_cannot_submit_verification(self):
        """Test that non-agents cannot submit verification"""
        regular_user = User.objects.create_user(
            email='regular@example.com',
            username='regular',
            password='testpass123'
        )
        
        self.client.login(username=regular_user.email, password='testpass123')
        
        url = reverse('agents:submit_verification')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 302)  # Redirect
        messages = list(response.wsgi_request._messages)
        self.assertEqual(str(messages[0]), 'Only agents can submit verification requests.')


class TestVerificationWorkflow(TestCase):
    """Test complete verification workflow"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        
        # Create agent
        self.agent_user = User.objects.create_user(
            email='agent@example.com',
            username='agentuser',
            password='testpass123',
            first_name='Agent',
            last_name='User',
            is_agent=True
        )
        self.agent_profile = AgentProfile.objects.create(
            user=self.agent_user,
            license_number='AG123456'
        )
        self.verification_request = AgentVerificationRequest.objects.create(
            agent_profile=self.agent_profile,
            status=AgentVerificationRequest.Status.PENDING
        )
        
        # Create moderator
        self.moderator_user = User.objects.create_user(
            email='moderator@example.com',
            username='moderator',
            password='testpass123',
            is_staff=True
        )
        
        # Set up moderator group and permissions
        self.moderator_group = Group.objects.create(name='agency_moderators')
        view_perm = Permission.objects.get(
            codename='view_agentverificationrequest',
            content_type__app_label='agents'
        )
        change_perm = Permission.objects.get(
            codename='change_agentverificationrequest',
            content_type__app_label='agents'
        )
        self.moderator_group.permissions.add(view_perm, change_perm)
        self.moderator_user.groups.add(self.moderator_group)
    
    @patch('django.contrib.auth.models.Group.objects.get')
    def test_complete_approval_workflow(self, mock_group_get):
        """Test complete workflow from submission to approval"""
        mock_group_get.return_value = self.moderator_group
        
        # 1. Agent submits verification
        self.client.login(username=self.agent_user.email, password='testpass123')
        
        url = reverse('agents:submit_verification')
        data = {
            'agency_name': 'Test Agency',
            'confirm_new_agency': 'true',
            'license_number': 'AG123456',
            'bio': 'Experienced agent with 5 years',
            'phone': '123-456-7890',
            'specialties': 'Residential, Commercial',
            'languages': 'English, Thai',
            'notes': 'Please verify my license'
        }
        
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        
        # 2. Moderator reviews and approves
        self.client.login(username=self.moderator_user.email, password='testpass123')
        
        detail_url = reverse('agents:verification_detail', kwargs={'pk': self.verification_request.pk})
        approve_data = {
            'action': 'approve',
            'rejection_reason': ''
        }
        
        response = self.client.post(detail_url, approve_data)
        self.assertEqual(response.status_code, 302)
        
        # 3. Verify final state
        self.verification_request.refresh_from_db()
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.APPROVED)
        
        self.agent_profile.refresh_from_db()
        self.assertTrue(self.agent_profile.is_verified)
    
    @patch('django.contrib.auth.models.Group.objects.get')
    def test_complete_rejection_resubmission_workflow(self, mock_group_get):
        """Test workflow from rejection to resubmission"""
        mock_group_get.return_value = self.moderator_group
        
        # 1. Initial rejection
        self.client.login(username=self.moderator_user.email, password='testpass123')
        
        detail_url = reverse('agents:verification_detail', kwargs={'pk': self.verification_request.pk})
        reject_data = {
            'action': 'reject',
            'rejection_reason': 'License number is invalid'
        }
        
        response = self.client.post(detail_url, reject_data)
        self.assertEqual(response.status_code, 302)
        
        self.verification_request.refresh_from_db()
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.REJECTED)
        
        # 2. Agent resubmits
        self.client.login(username=self.agent_user.email, password='testpass123')
        
        resubmit_url = reverse('agents:verification_resubmit')
        resubmit_data = {
            'agency_name': 'Test Agency',
            'confirm_new_agency': 'true',
            'license_number': 'AG999999',  # Updated license
            'bio': 'Updated bio',
            'phone': '123-456-7890',
            'specialties': 'Residential, Commercial',
            'languages': 'English, Thai',
            'notes': 'Fixed the license number'
        }
        
        response = self.client.post(resubmit_url, resubmit_data)
        self.assertEqual(response.status_code, 302)
        
        # 3. Verify resubmission
        self.verification_request.refresh_from_db()
        self.assertEqual(self.verification_request.status, AgentVerificationRequest.Status.RESUBMITTED)
        self.assertEqual(self.verification_request.notes, 'Fixed the license number')
        
        self.agent_profile.refresh_from_db()
        self.assertEqual(self.agent_profile.license_number, 'AG999999')
