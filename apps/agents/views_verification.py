from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView, DetailView
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic.edit import FormView
from django import forms
from django.core.exceptions import ValidationError
from django.db import models
import os

from .models import AgentVerificationRequest, AgentProfile, VerificationDocument, Agency
from .forms import AgentProfileForm
from .validators import ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from .email import notify_agent_of_approval, notify_agent_of_rejection
from apps.notifications.models import Notification
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
import logging

logger = logging.getLogger(__name__)
User = get_user_model()


def get_or_create_support_user():
    """Get or create the official support account for automated messages."""
    support_user, created = User.objects.get_or_create(
        username='freerealestate_support',
        defaults={
            'email': 'support@freerealestate.com',
            'first_name': 'Freerealestate',
            'last_name': 'Support',
            'is_active': True,
        }
    )
    return support_user


def send_support_notification_to_moderators(agent_user, verification_request):
    """Send an in-app message from the support account to all agency moderators."""
    try:
        from apps.messaging.models import Thread, Message
        support_user = get_or_create_support_user()
        moderators_group = Group.objects.get(name='agency_moderators')
        
        for moderator in moderators_group.user_set.filter(is_active=True):
            thread = Thread.get_or_create_thread(
                support_user, moderator,
                subject='New Agent Verification Request'
            )
            Message.objects.create(
                thread=thread,
                sender=support_user,
                content=(
                    f"A new agent verification request has been submitted by "
                    f"{agent_user.get_full_name() or agent_user.email}.\n\n"
                    f"Agency: {verification_request.agent_profile.agency.name if verification_request.agent_profile.agency else 'N/A'}\n"
                    f"License: {verification_request.agent_profile.license_number or 'N/A'}\n\n"
                    f"Please review it in the admin panel."
                )
            )
    except Group.DoesNotExist:
        logger.warning("agency_moderators group not found - cannot send support messages")
    except Exception as e:
        logger.error(f"Error sending support notification: {e}")


def validate_uploaded_documents(request, documents):
    """Validate uploaded documents for verification requests.
    
    Checks file size, extension, and viruses for each document.
    Returns (is_valid, error_message) tuple.
    """
    from .validators import validate_no_virus
    
    for doc in documents:
        if doc.size > MAX_FILE_SIZE:
            return False, f"File {doc.name} is too large. Maximum size is 10MB."
        
        file_ext = os.path.splitext(doc.name)[1].lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            return False, (
                f"File {doc.name} has invalid type. Allowed types: PDF, JPG, JPEG, PNG."
            )
        
        # Virus scan
        try:
            validate_no_virus(doc)
        except ValidationError as e:
            return False, str(e.messages[0])
    
    return True, None


class VerificationRequestForm(forms.Form):
    """Form for approving/rejecting verification requests.
    
    Used by moderators to review agent verification requests.
    Requires a rejection reason when rejecting.
    """
    action = forms.ChoiceField(
        choices=[('approve', 'Approve'), ('reject', 'Reject')],
        widget=forms.RadioSelect
    )
    rejection_reason = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 4}),
        required=False,
        help_text="Required if rejecting the request"
    )
    
    def clean(self):
        """Validate form data.
        
        Ensures rejection reason is provided when action is reject.
        
        Returns:
            dict: Cleaned form data
        """
        cleaned_data = super().clean()
        if cleaned_data.get('action') == 'reject' and not cleaned_data.get('rejection_reason'):
            self.add_error('rejection_reason', 'This field is required.')
        return cleaned_data


class VerificationRequestListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List all verification requests for moderators.
    
    Displays paginated list of verification requests with filtering
    by status and search functionality. Requires 'view_agentverificationrequest'
    permission.
    """
    model = AgentVerificationRequest
    template_name = 'apps/agents/verification_list.html'
    context_object_name = 'requests'
    permission_required = 'agents.view_agentverificationrequest'
    raise_exception = True
    paginate_by = 20
    
    def get_queryset(self):
        queryset = super().get_queryset().select_related('agent_profile__user', 'reviewed_by')
        
        # Filter by status
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Search by name, email, or username
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                models.Q(agent_profile__user__first_name__icontains=search_query) |
                models.Q(agent_profile__user__last_name__icontains=search_query) |
                models.Q(agent_profile__user__email__icontains=search_query) |
                models.Q(agent_profile__user__username__icontains=search_query)
            )
        
        # Order by status priority (pending first) then date
        priority_order = {
            'pending': 0,
            'resubmitted': 1,
            'rejected': 2,
            'approved': 3,
            'cancelled': 4
        }
        queryset = sorted(
            queryset,
            key=lambda x: (priority_order.get(x.status, 5), -x.submitted_at.timestamp())
        )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_filter'] = self.request.GET.get('status', '')
        context['search_query'] = self.request.GET.get('search', '')
        context['status_choices'] = AgentVerificationRequest.Status.choices
        return context


class VerificationRequestDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView, FormView):
    """View and manage a single verification request.
    
    Shows verification request details and allows moderators to approve
    or reject the request. Requires 'change_agentverificationrequest'
    permission.
    """
    model = AgentVerificationRequest
    template_name = 'apps/agents/verification_detail.html'
    context_object_name = 'verification_request'
    form_class = VerificationRequestForm
    permission_required = 'agents.change_agentverificationrequest'
    success_url = reverse_lazy('agents:verification_list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        return context
    
    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        
        if form.is_valid():
            action = form.cleaned_data['action']
            
            if action == 'approve':
                self.object.approve(request.user)
                messages.success(request, f"Verification request for {self.object.agent_profile.user.get_full_name() or self.object.agent_profile.user.email} has been approved.")
                
                # Send notification to agent
                Notification.objects.create(
                    user=self.object.agent_profile.user,
                    title="Agent Verification Approved",
                    message="Congratulations! Your agent verification has been approved. You are now a verified agent.",
                    notification_type='info'
                )
                
                # Send email notification to agent
                notify_agent_of_approval(self.object)
                
            elif action == 'reject':
                reason = form.cleaned_data['rejection_reason']
                self.object.reject(request.user, reason)
                messages.success(request, f"Verification request for {self.object.agent_profile.user.get_full_name() or self.object.agent_profile.user.email} has been rejected.")
                
                # Send notification to agent
                Notification.objects.create(
                    user=self.object.agent_profile.user,
                    title="Agent Verification Rejected",
                    message=f"Your agent verification has been rejected. Reason: {reason}",
                    notification_type='warning'
                )
                
                # Send email notification to agent
                notify_agent_of_rejection(self.object)
            
            return redirect(self.get_success_url())
        
        return self.form_invalid(form)


@login_required
def resubmit_verification_request(request):
    """Allow agents to resubmit their verification request"""
    try:
        agent_profile = request.user.agent_profile
        verification_request = agent_profile.verification_request
        
        if verification_request.status not in [AgentVerificationRequest.Status.REJECTED]:
            messages.error(request, _("You can only resubmit rejected verification requests."))
            return redirect('agents:detail', username=request.user.username)
        
        if request.method == 'POST':
            form = AgentProfileForm(request.POST, instance=agent_profile, for_verification=True)
            if form.is_valid():
                # Update agent profile
                agent_profile = form.save()
                
                # Handle document uploads with server-side validation
                documents = request.FILES.getlist('documents')
                if documents:
                    is_valid, error_msg = validate_uploaded_documents(request, documents)
                    if not is_valid:
                        messages.error(request, error_msg)
                        return render(request, 'apps/agents/resubmit_verification.html', {
                            'form': form,
                            'verification_request': verification_request
                        })
                    
                    for doc in documents:
                        file_ext = os.path.splitext(doc.name)[1].lower()
                        file_extension = file_ext.lstrip('.')
                        VerificationDocument.objects.create(
                            verification_request=verification_request,
                            file=doc,
                            filename=doc.name,
                            file_type=file_extension
                        )
                
                        # Update verification request
                notes = request.POST.get('notes', '')
                verification_request._history_user = request.user
                verification_request._history_notes = f'Resubmitted: {notes}' if notes else 'Request resubmitted'
                verification_request.status = AgentVerificationRequest.Status.RESUBMITTED
                verification_request.notes = notes
                verification_request.resubmitted_at = timezone.now()
                verification_request.reviewed_at = None
                verification_request.reviewed_by = None
                verification_request.rejection_reason = ''
                verification_request.cancelled_at = None
                verification_request.cancelled_by = None
                verification_request.save()
                
                messages.success(request, _("Your verification request has been resubmitted for review."))
                
                # Notify moderators
                try:
                    moderators = Group.objects.get(name='agency_moderators').user_set.all()
                    for moderator in moderators:
                        Notification.objects.create(
                            user=moderator,
                            title="New Verification Request Resubmitted",
                            message=f"{request.user.get_full_name() or request.email} has resubmitted their agent verification request.",
                            notification_type='message',
                            sender_id=request.user.id
                        )
                except Group.DoesNotExist:
                    logger.warning("agency_moderators group not found - unable to send notifications")
                
                return redirect('agents:detail', username=request.user.username)
        else:
            form = AgentProfileForm(instance=agent_profile)
        
        return render(request, 'apps/agents/resubmit_verification.html', {
            'form': form,
            'verification_request': verification_request,
            'agency_list': list(Agency.objects.filter(is_active=True).values_list('name', flat=True))
        })
        
    except AgentProfile.DoesNotExist:
        messages.error(request, _("You don't have an agent profile."))
        return redirect('agents:profile_create')


@login_required
def submit_verification_request(request):
    """Submit a verification request for existing agents"""
    from django.contrib.auth.decorators import user_passes_test
    
    if not request.user.is_agent:
        messages.error(request, _("Only agents can submit verification requests."))
        return redirect('agents:profile_create')
    
    try:
        agent_profile = request.user.agent_profile
        
        # Check if already verified
        if agent_profile.is_verified:
            messages.info(request, _("Your account is already verified."))
            return redirect('agents:detail', username=request.user.username)
        
        # Check if there's already a pending request
        existing_request = AgentVerificationRequest.objects.filter(
            agent_profile=agent_profile,
            status__in=[AgentVerificationRequest.Status.PENDING, AgentVerificationRequest.Status.RESUBMITTED]
        ).first()
        
        if existing_request:
            messages.warning(request, _("You already have a verification request pending review."))
            return redirect('agents:detail', username=request.user.username)
        
        if request.method == 'POST':
            form = AgentProfileForm(request.POST, instance=agent_profile, for_verification=True)
            if form.is_valid():
                # Update user profile fields if provided
                user_updated = False
                if not request.user.username and request.POST.get('username'):
                    request.user.username = request.POST.get('username')
                    user_updated = True
                if not request.user.first_name and request.POST.get('first_name'):
                    request.user.first_name = request.POST.get('first_name')
                    user_updated = True
                if not request.user.last_name and request.POST.get('last_name'):
                    request.user.last_name = request.POST.get('last_name')
                    user_updated = True
                if user_updated:
                    request.user.save()
                
                # Update agent profile
                agent_profile = form.save()
                
                # Create or update verification request
                verification_request, created = AgentVerificationRequest.objects.update_or_create(
                    agent_profile=agent_profile,
                    defaults={
                        'status': AgentVerificationRequest.Status.PENDING,
                        'submitted_at': timezone.now(),
                        'reviewed_at': None,
                        'reviewed_by': None,
                        'rejection_reason': '',
                        'resubmitted_at': None
                    }
                )
                
                # Always update notes field (defaults don't apply on updates)
                verification_request.notes = request.POST.get('notes', '')
                verification_request.save()
                
                # Handle document uploads with server-side validation
                documents = request.FILES.getlist('documents')
                if documents:
                    is_valid, error_msg = validate_uploaded_documents(request, documents)
                    if not is_valid:
                        messages.error(request, error_msg)
                        return render(request, 'apps/agents/submit_verification.html', {
                            'form': form,
                            'agent_profile': agent_profile
                        })
                    
                    for doc in documents:
                        file_ext = os.path.splitext(doc.name)[1].lower()
                        file_extension = file_ext.lstrip('.')
                        VerificationDocument.objects.create(
                            verification_request=verification_request,
                            file=doc,
                            filename=doc.name,
                            file_type=file_extension
                        )
                
                if created:
                    messages.success(request, _("Your verification request has been submitted successfully."))
                else:
                    messages.info(request, _("Your verification request has been updated."))
                
                # Notify moderators
                try:
                    moderators = Group.objects.get(name='agency_moderators').user_set.all()
                    for moderator in moderators:
                        Notification.objects.create(
                            user=moderator,
                            title="New Verification Request",
                            message=f"{request.user.get_full_name() or request.user.email} has submitted their agent verification request.",
                            notification_type='message',
                            sender_id=request.user.id
                        )
                except Group.DoesNotExist:
                    logger.warning("agency_moderators group not found - unable to send notifications")
                
                # Send support message to moderators
                send_support_notification_to_moderators(request.user, verification_request)
                
                return redirect('agents:detail', username=request.user.username)
        else:
            form = AgentProfileForm(instance=agent_profile)
        
        return render(request, 'apps/agents/submit_verification.html', {
            'form': form,
            'agent_profile': agent_profile,
            'agency_list': list(Agency.objects.filter(is_active=True).values_list('name', flat=True))
        })
        
    except AgentProfile.DoesNotExist:
        messages.error(request, _("Please complete your agent profile first."))
        return redirect('agents:profile_create')


@login_required
def cancel_verification_request(request, pk):
    """Cancel a pending verification request"""
    from django.contrib.auth.decorators import user_passes_test
    
    if not request.user.is_agent:
        messages.error(request, _("Only agents can cancel verification requests."))
        return redirect('agents:detail', username=request.user.username)
    
    try:
        agent_profile = request.user.agent_profile
        
        # Get the verification request
        verification_request = get_object_or_404(
            AgentVerificationRequest,
            pk=pk,
            agent_profile=agent_profile
        )
        
        # Can only cancel pending or resubmitted requests
        if verification_request.status not in [
            AgentVerificationRequest.Status.PENDING,
            AgentVerificationRequest.Status.RESUBMITTED
        ]:
            messages.error(request, _("You cannot cancel a request that has been reviewed."))
            return redirect('agents:detail', username=request.user.username)
        
        # Update status to cancelled
        verification_request._history_user = request.user
        verification_request._history_notes = 'Request cancelled by agent'
        verification_request.status = AgentVerificationRequest.Status.CANCELLED
        verification_request.cancelled_at = timezone.now()
        verification_request.cancelled_by = request.user
        verification_request.save()
        
        messages.success(request, _("Your verification request has been cancelled."))
        return redirect('agents:detail', username=request.user.username)
        
    except AgentProfile.DoesNotExist:
        messages.error(request, _("Agent profile not found."))
        return redirect('agents:detail', username=request.user.username)
