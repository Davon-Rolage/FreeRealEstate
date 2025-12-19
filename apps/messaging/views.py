from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Q, Count, OuterRef, Subquery, Max, Case, When, BooleanField
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.generic import ListView, DetailView, CreateView
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator

from .models import Thread, Message
from .forms import ComposeForm
from apps.accounts.models import User
from apps.core.models import Listing
from apps.notifications.tasks import (
    notify_agent_of_inquiry_task,
    notify_user_inquiry_receipt_task,
)


class InboxView(LoginRequiredMixin, ListView):
    """Main messaging inbox - shows all conversation threads"""
    model = Thread
    template_name = 'apps/messaging/inbox.html'
    context_object_name = 'threads'
    paginate_by = 20
    
    def get_queryset(self):
        """Get threads where user is either sender or recipient, excluding blocked users"""
        user = self.request.user
        
        # Get users that the current user has blocked
        from apps.accounts.models import BlockedUser
        blocked_users = BlockedUser.objects.filter(blocker=user).values_list('blocked_id', flat=True)
        
        # Get users that have blocked the current user
        users_who_blocked = BlockedUser.objects.filter(blocked=user).values_list('blocker_id', flat=True)
        
        # Combine both lists
        excluded_users = list(blocked_users) + list(users_who_blocked)
        
        # Subquery to get the last message for each thread
        last_message_subquery = Message.objects.filter(
            thread=OuterRef('pk')
        ).order_by('-created_at').values('content')[:1]
        
        last_message_time_subquery = Message.objects.filter(
            thread=OuterRef('pk')
        ).order_by('-created_at').values('created_at')[:1]
        
        last_message_sender_subquery = Message.objects.filter(
            thread=OuterRef('pk')
        ).order_by('-created_at').values('sender__username')[:1]
        
        queryset = Thread.objects.filter(
            Q(sender=user) | Q(recipient=user),
            is_active=True
        ).exclude(
            # Exclude soft deleted threads only
            Q(sender=user, deleted_by_sender=True) | Q(recipient=user, deleted_by_recipient=True)
        ).select_related(
            'sender', 'recipient',
            'sender__profile', 'recipient__profile'
        ).annotate(
            message_count=Count('messages'),
            unread_count=Count(
                'messages',
                filter=Q(messages__is_read=False) & ~Q(messages__sender=user)
            ),
            last_message_content=Subquery(last_message_subquery),
            last_message_time=Subquery(last_message_time_subquery),
            last_message_sender=Subquery(last_message_sender_subquery),
            # Annotate is_pinned based on whether user is sender or recipient
            is_pinned=Case(
                When(sender=user, then='is_pinned_by_sender'),
                When(recipient=user, then='is_pinned_by_recipient'),
                default=False,
                output_field=BooleanField()
            ),
        ).order_by('-is_pinned', '-updated_at')  # Pinned first, then by date
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Messages'
        context['active_tab'] = 'inbox'
        
        # Get messaging statistics
        user = self.request.user
        context['unread_threads_count'] = sum(
            1 for thread in context['threads'] if thread.unread_count > 0
        )
        context['total_threads_count'] = context['threads'].paginator.count if hasattr(context['threads'], 'paginator') else len(context['threads'])
        
        # Add block status to each thread
        from apps.accounts.models import BlockedUser
        for thread in context['threads']:
            if thread.sender == user:
                other_user = thread.recipient
            else:
                other_user = thread.sender
            
            if other_user and other_user != user:
                thread.is_blocked = BlockedUser.objects.filter(
                    blocker=user,
                    blocked=other_user
                ).exists()
                thread.is_blocked_by = BlockedUser.objects.filter(
                    blocker=other_user,
                    blocked=user
                ).exists()
            else:
                thread.is_blocked = False
                thread.is_blocked_by = False
        
        return context


class ThreadView(LoginRequiredMixin, DetailView):
    """View and manage a specific conversation thread"""
    model = Thread
    template_name = 'apps/messaging/thread.html'
    context_object_name = 'thread'
    
    def get_queryset(self):
        return Thread.objects.filter(
            Q(sender=self.request.user) | Q(recipient=self.request.user),
            is_active=True
        ).select_related('sender', 'recipient').prefetch_related('messages__sender')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        thread = context['thread']
        user = self.request.user
        
        # Get the other participant
        if thread.sender == user:
            other_user = thread.recipient
        else:
            other_user = thread.sender
        context['other_user'] = other_user
        
        # Check block status
        from apps.accounts.models import BlockedUser
        is_blocked = BlockedUser.objects.filter(
            blocker=user, blocked=other_user
        ).exists()
        is_blocked_by = BlockedUser.objects.filter(
            blocker=other_user, blocked=user
        ).exists()
        
        # Add block status to context
        context['is_blocked'] = is_blocked
        context['is_blocked_by'] = is_blocked_by
        
        # Mark messages as read
        thread.mark_as_read(user)
        
        context['messages'] = [
            msg for msg in thread.messages.all().order_by('created_at')
            if msg.is_visible_to(self.request.user)
        ]
        context['page_title'] = f"Conversation with {context['other_user'].username}"
        
        return context
    
    def render_to_response(self, context, **response_kwargs):
        # Handle AJAX requests for dynamic loading
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # Return only the chat container partial
            return self.response_class(
                request=self.request,
                template='apps/messaging/partials/thread_content.html',
                context=context,
                using=self.template_engine,
                **response_kwargs
            )
        return super().render_to_response(context, **response_kwargs)


class ComposeView(LoginRequiredMixin, CreateView):
    """Start a new conversation"""
    model = Thread
    form_class = ComposeForm
    template_name = 'apps/messaging/compose.html'
    success_url = reverse_lazy('messaging:inbox')
    
    def dispatch(self, request, *args, **kwargs):
        """Check for existing conversation and redirect if found"""
        recipient_id = request.GET.get('recipient')
        is_property_inquiry = self._is_truthy(request.GET.get('property_inquiry'))
        if recipient_id and request.user.is_authenticated and not is_property_inquiry:
            try:
                recipient = User.objects.get(id=recipient_id, is_active=True)
                
                # Check if this is a "Saved Messages" conversation (messaging yourself)
                is_saved_messages = recipient.id == request.user.id
                
                # Check if users are blocked
                if not is_saved_messages:
                    from apps.accounts.models import BlockedUser
                    is_blocked = BlockedUser.objects.filter(
                        blocker=request.user, blocked=recipient
                    ).exists()
                    is_blocked_by = BlockedUser.objects.filter(
                        blocker=recipient, blocked=request.user
                    ).exists()
                    
                    if is_blocked or is_blocked_by:
                        messages.error(request, "You cannot message this user.")
                        return redirect('messaging:inbox')
                
                # Check if thread already exists between these users
                if is_saved_messages:
                    existing_thread = Thread.objects.filter(
                        sender=request.user,
                        recipient=request.user,
                        is_active=True
                    ).first()
                else:
                    existing_thread = Thread.objects.filter(
                        Q(sender=request.user, recipient=recipient) |
                        Q(sender=recipient, recipient=request.user),
                        is_active=True
                    ).first()
                
                # if existing_thread:
                #     # Thread exists, redirect to inbox with thread selected
                #     return redirect(f"{reverse_lazy('messaging:inbox')}?thread={existing_thread.pk}")

                    
            except User.DoesNotExist:
                pass  # Continue to normal compose view if recipient not found
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'New Message'
        # Include current user for "Saved Messages" feature
        context['users'] = User.objects.filter(
            is_active=True
        ).order_by('username')
        
        # Pre-fill recipient if provided
        recipient_id = self.request.GET.get('recipient')
        if recipient_id:
            try:
                recipient = User.objects.get(id=recipient_id)
                context['recipient'] = recipient
                
                # Check block status
                from apps.accounts.models import BlockedUser
                context['is_blocked'] = BlockedUser.objects.filter(
                    blocker=self.request.user,
                    blocked=recipient
                ).exists()
                context['is_blocked_by'] = BlockedUser.objects.filter(
                    blocker=recipient,
                    blocked=self.request.user
                ).exists()
            except User.DoesNotExist:
                pass
        
        context['property_inquiry'] = self._is_truthy(self.request.GET.get('property_inquiry'))
        listing_id = self.request.GET.get('listing_id')
        if listing_id:
            context['property_listing_id'] = listing_id

        return context
    
    def form_valid(self, form):
        # Set the sender
        form.instance.sender = self.request.user
        
        # Get recipient from hidden field (set by JavaScript)
        recipient_id = self.request.POST.get('recipient')
        if not recipient_id:
            form.add_error(None, 'Please select a recipient')
            return self.form_invalid(form)
        
        try:
            recipient = User.objects.get(id=recipient_id, is_active=True)
        except User.DoesNotExist:
            form.add_error(None, 'Invalid recipient')
            return self.form_invalid(form)
        
        # Check block status
        from apps.accounts.models import BlockedUser
        is_blocked = BlockedUser.objects.filter(
            blocker=self.request.user,
            blocked=recipient
        ).exists()
        is_blocked_by = BlockedUser.objects.filter(
            blocker=recipient,
            blocked=self.request.user
        ).exists()
        
        if is_blocked:
            form.add_error(None, 'You blocked this user and cannot send messages to them.')
            return self.form_invalid(form)
        elif is_blocked_by:
            form.add_error(None, 'Cannot write messages to this user.')
            return self.form_invalid(form)
        
        # Check if this is a "Saved Messages" conversation (messaging yourself)
        is_saved_messages = recipient.id == self.request.user.id
        
        message_content = form.cleaned_data['content']
        is_property_inquiry = self._is_truthy(self.request.POST.get('property_inquiry'))
        listing = None
        listing_id = self.request.POST.get('listing_id')
        if listing_id:
            listing = Listing.objects.filter(id=listing_id).first()
            if listing and listing.user_id != recipient.id:
                listing = None
        
        # Check if thread already exists between these users
        if is_saved_messages:
            # For Saved Messages, look for thread where sender == recipient == current user
            existing_thread = Thread.objects.filter(
                sender=self.request.user,
                recipient=self.request.user,
                is_active=True
            ).first()
        else:
            existing_thread = Thread.objects.filter(
                Q(sender=self.request.user, recipient=recipient) |
                Q(sender=recipient, recipient=self.request.user),
                is_active=True
            ).first()
        
        if existing_thread:
            # Thread exists, create message and redirect to thread view
            Message.objects.create(
                thread=existing_thread,
                sender=self.request.user,
                content=message_content
            )
            self._maybe_trigger_property_inquiry_notifications(
                is_property_inquiry=is_property_inquiry,
                listing=listing,
                recipient=recipient,
                message_content=message_content,
                thread=existing_thread,
            )
            return redirect(reverse_lazy('messaging:inbox'))
        
        # No existing thread, create new one
        form.instance.recipient = recipient
        
        # For Saved Messages, set subject
        if is_saved_messages:
            form.instance.subject = 'Saved Messages'
        
        response = super().form_valid(form)
        
        # Create the initial message
        Message.objects.create(
            thread=self.object,
            sender=self.request.user,
            content=message_content
        )
        
        self._maybe_trigger_property_inquiry_notifications(
            is_property_inquiry=is_property_inquiry,
            listing=listing,
            recipient=recipient,
            message_content=message_content,
            thread=self.object,
        )

        # Redirect to the new thread directly
        return redirect(reverse_lazy('messaging:thread', kwargs={'pk': self.object.pk}))

    @staticmethod
    def _is_truthy(value):
        if value is None:
            return False
        return str(value).lower() in {'1', 'true', 'yes', 'on'}

    def _maybe_trigger_property_inquiry_notifications(self, *, is_property_inquiry, listing, recipient, message_content, thread):
        if not is_property_inquiry or not recipient or not thread:
            return

        notify_agent_of_inquiry_task.delay(
            agent_user_id=recipient.id,
            sender_user_id=self.request.user.id,
            message=message_content,
            thread_id=thread.id,
            listing_id=listing.id if listing else None,
        )

        notify_user_inquiry_receipt_task.delay(
            user_id=self.request.user.id,
            agent_user_id=recipient.id,
            message=message_content,
            thread_id=thread.id,
            listing_id=listing.id if listing else None,
        )


@login_required
@require_POST
def send_message(request, thread_id):
    """Send a new message in an existing thread"""
    thread = get_object_or_404(Thread, id=thread_id, is_active=True)
    
    # Check if user is part of this thread
    if thread.sender != request.user and thread.recipient != request.user:
        return HttpResponseBadRequest("You are not authorized to send messages in this thread")
    
    content = request.POST.get('content', '').strip()
    if not content:
        return HttpResponseBadRequest("Message content cannot be empty")
    
    # Create message
    message = Message.objects.create(
        thread=thread,
        sender=request.user,
        content=content
    )
    
    return JsonResponse({
        'success': True,
        'id': message.id,
        'message_id': message.id,
        'content': message.content,
        'created_at': message.created_at.strftime('%H:%M'),
        'created_at_iso': message.created_at.isoformat(),
        'sender': message.sender.username
    })


@login_required
def search_users(request):
    """Search for users to start a conversation with (including self for Saved Messages)"""
    query = request.GET.get('q', '').strip()
    users = []
    
    if query:
        # Include current user in search results for "Saved Messages" feature
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query),
            is_active=True
        ).select_related('profile').order_by('username')[:10]
    
    user_data = []
    for user in users:
        try:
            avatar_url = user.profile.profile_picture.url
        except Exception:
            avatar_url = None
        
        # Check if this is the current user (for Saved Messages)
        is_self = user.id == request.user.id
        
        user_data.append({
            'id': user.id,
            'username': user.username,
            'full_name': 'Saved Messages' if is_self else (user.get_full_name() or user.username),
            'email': user.email,
            'avatar_url': avatar_url,
            'is_agent': user.is_agent,
            'is_self': is_self
        })
    
    return JsonResponse({'users': user_data})


@login_required
def contact_agent(request, listing_id):
    """Start a conversation with an agent about a specific listing"""
    listing = get_object_or_404(Listing, id=listing_id, is_active=True)
    
    # Check if thread already exists
    existing_thread = Thread.objects.filter(
        sender=request.user,
        recipient=listing.user,
        is_active=True
    ).first()
    
    if existing_thread:
        return redirect(f"{reverse_lazy('messaging:inbox')}?thread={existing_thread.pk}")
    
    # Create new thread
    thread = Thread.objects.create(
        sender=request.user,
        recipient=listing.user,
        subject=f"Question about {listing.title}"
    )
    
    # Create initial message
    Message.objects.create(
        thread=thread,
        sender=request.user,
        content=f"Hi, I'm interested in your property: {listing.title}\n\n"
    )
    
    return redirect(f"{reverse_lazy('messaging:inbox')}?thread={thread.pk}")


@login_required
@require_POST
def delete_thread(request, thread_id):
    """Delete/deactivate a thread"""
    thread = get_object_or_404(Thread, id=thread_id, is_active=True)
    
    # Check if user is part of this thread
    if thread.sender != request.user and thread.recipient != request.user:
        return HttpResponseBadRequest("You are not authorized to delete this thread")
    
    thread.is_active = False
    thread.save()
    
    return JsonResponse({'success': True})


@login_required
@require_POST
def mark_thread_read(request, thread_id):
    """Mark all messages in a thread as read"""
    thread = get_object_or_404(Thread, id=thread_id, is_active=True)
    
    # Check if user is part of this thread
    if thread.sender != request.user and thread.recipient != request.user:
        return HttpResponseBadRequest("You are not authorized to access this thread")
    
    thread.mark_as_read(request.user)
    
    return JsonResponse({'success': True})


@login_required
@require_POST
def delete_message(request, message_id):
    """Delete a message for the current user or both users"""
    import json
    from django.utils import timezone
    from datetime import timedelta
    
    message = get_object_or_404(Message, id=message_id)
    thread = message.thread
    
    # Check if user is part of this thread
    if thread.sender != request.user and thread.recipient != request.user:
        return HttpResponseBadRequest("You are not authorized to delete this message")
    
    # Parse JSON body for delete_for_both option
    try:
        data = json.loads(request.body)
        delete_for_both = data.get('delete_for_both', False)
    except (json.JSONDecodeError, ValueError):
        delete_for_both = request.POST.get('delete_for_both', 'false').lower() == 'true'
    
    # Only the sender can delete for both
    is_message_sender = message.sender == request.user
    if delete_for_both and not is_message_sender:
        delete_for_both = False
    
    # Check 1-day time limit for delete for everyone
    if delete_for_both:
        one_day_ago = timezone.now() - timedelta(days=1)
        if message.created_at < one_day_ago:
            delete_for_both = False
    
    message.delete_for_user(request.user, delete_for_both=delete_for_both)
    
    return JsonResponse({
        'success': True,
        'message_id': message_id,
        'deleted_for_both': delete_for_both
    })


@login_required
@require_POST
def toggle_pin_thread(request, thread_id):
    """Toggle pin status for a thread"""
    thread = get_object_or_404(Thread, id=thread_id, is_active=True)
    
    # Check if user is part of this thread
    if thread.sender != request.user and thread.recipient != request.user:
        return HttpResponseBadRequest("You are not authorized to pin this thread")
    
    is_pinned = thread.toggle_pin(request.user)
    
    return JsonResponse({
        'success': True,
        'thread_id': thread_id,
        'is_pinned': is_pinned
    })
