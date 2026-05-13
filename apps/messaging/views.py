from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Q, Count, OuterRef, Subquery, Max, Case, When, BooleanField, Exists
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.generic import ListView, DetailView, CreateView
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError

from .models import Thread, Message
from .forms import ComposeForm
from .rate_limiter import is_rate_limited, get_rate_limit_key
from apps.accounts.models import User
from apps.listings.models import Listing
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
        
        from apps.accounts.models import BlockedUser

        # Annotate block status to avoid N+1 queries in get_context_data
        blocked_by_me = BlockedUser.objects.filter(
            blocker=user, blocked=OuterRef('sender') if True else OuterRef('recipient')
        )
        # We need two separate Exists annotations for sender and recipient
        sender_is_blocked = Exists(
            BlockedUser.objects.filter(blocker=user, blocked=OuterRef('sender'))
        )
        recipient_is_blocked = Exists(
            BlockedUser.objects.filter(blocker=user, blocked=OuterRef('recipient'))
        )
        sender_blocked_me = Exists(
            BlockedUser.objects.filter(blocker=OuterRef('sender'), blocked=user)
        )
        recipient_blocked_me = Exists(
            BlockedUser.objects.filter(blocker=OuterRef('recipient'), blocked=user)
        )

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
            _sender_is_blocked=sender_is_blocked,
            _recipient_is_blocked=recipient_is_blocked,
            _sender_blocked_me=sender_blocked_me,
            _recipient_blocked_me=recipient_blocked_me,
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

        # Add block status to each thread using pre-annotated values
        for thread in context['threads']:
            if thread.sender == user:
                thread.is_blocked = thread._sender_is_blocked
                thread.is_blocked_by = thread._sender_blocked_me
            else:
                thread.is_blocked = thread._recipient_is_blocked
                thread.is_blocked_by = thread._recipient_blocked_me

        return context


class ThreadView(LoginRequiredMixin, DetailView):
    """View and manage a specific conversation thread"""
    model = Thread
    template_name = 'apps/messaging/thread.html'
    context_object_name = 'thread'

    def get_queryset(self):
        user = self.request.user
        return Thread.objects.filter(
            Q(sender=user) | Q(recipient=user),
            is_active=True
        ).exclude(
            Q(sender=user, deleted_by_sender=True) | Q(recipient=user, deleted_by_recipient=True)
        ).select_related('sender', 'recipient')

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

        # Paginate messages: load last 50 by default, support ?page=N for older
        all_messages = [
            msg for msg in thread.messages.select_related('sender').order_by('created_at')
            if msg.is_visible_to(user)
        ]
        page_num = self.request.GET.get('page')
        if page_num:
            paginator = Paginator(all_messages, 50)
            page = paginator.get_page(page_num)
            context['messages'] = page.object_list
            context['has_older_messages'] = page.has_next()
        else:
            # Default: show last 50 messages
            context['messages'] = all_messages[-50:] if len(all_messages) > 50 else all_messages
            context['has_older_messages'] = len(all_messages) > 50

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
        # NOTE: Full user list removed for performance. Use search_users AJAX endpoint instead.
        context['users'] = []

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
    # Rate limit: 30 messages per minute per user
    rate_key = get_rate_limit_key('msg_send', str(request.user.id))
    if is_rate_limited(rate_key, limit=30, window=60):
        return JsonResponse({'success': False, 'error': 'Rate limit exceeded. Please wait before sending more messages.'}, status=429)

    thread = get_object_or_404(Thread, id=thread_id, is_active=True)

    # Check if user is part of this thread
    if thread.sender != request.user and thread.recipient != request.user:
        return HttpResponseBadRequest("You are not authorized to send messages in this thread")

    content = request.POST.get('content', '').strip()
    if not content:
        return HttpResponseBadRequest("Message content cannot be empty")
    if len(content) > 2000:
        return HttpResponseBadRequest("Message content exceeds 2000 characters")

    # Validate content via model validators
    msg = Message(thread=thread, sender=request.user, content=content)
    try:
        msg.full_clean()
    except ValidationError as e:
        return HttpResponseBadRequest(str(e))

    msg.save()

    return JsonResponse({
        'success': True,
        'id': msg.id,
        'message_id': msg.id,
        'content': msg.content,
        'created_at': msg.created_at.strftime('%H:%M'),
        'created_at_iso': msg.created_at.isoformat(),
        'sender': msg.sender.username
    })


@login_required
def search_users(request):
    """Search for users to start a conversation with (including self for Saved Messages)"""
    query = request.GET.get('q', '').strip()
    users = []
    
    if query:
        # Include current user in search results for "Saved Messages" feature
        # NOTE: email is intentionally excluded to prevent PII leakage
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query),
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
            'avatar_url': avatar_url,
            'is_agent': user.is_agent,
            'is_self': is_self
        })
    
    return JsonResponse({'users': user_data})


@login_required
def contact_agent(request, listing_id):
    """Start a conversation with an agent about a specific listing"""
    listing = get_object_or_404(Listing, id=listing_id, is_active=True)

    # Validate listing is actually active/published
    if hasattr(listing, 'status') and listing.status != 'active':
        messages.error(request, "This listing is no longer available.")
        return redirect('listings:listing_list')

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
    """Soft-delete a thread for the current user only"""
    thread = get_object_or_404(Thread, id=thread_id, is_active=True)

    # Check if user is part of this thread
    if thread.sender != request.user and thread.recipient != request.user:
        return HttpResponseBadRequest("You are not authorized to delete this thread")

    # Use per-user soft delete flags instead of deactivating for both
    if thread.sender == request.user:
        thread.deleted_by_sender = True
        thread.save(update_fields=['deleted_by_sender'])
    else:
        thread.deleted_by_recipient = True
        thread.save(update_fields=['deleted_by_recipient'])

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
