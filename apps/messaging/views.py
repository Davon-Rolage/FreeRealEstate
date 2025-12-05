from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Q, Count, OuterRef, Subquery, Max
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


class InboxView(LoginRequiredMixin, ListView):
    """Main messaging inbox - shows all conversation threads"""
    model = Thread
    template_name = 'apps/messaging/inbox.html'
    context_object_name = 'threads'
    paginate_by = 20
    
    def get_queryset(self):
        """Get threads where user is either sender or recipient"""
        user = self.request.user
        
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
        ).order_by('-updated_at')
        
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
        
        # Mark messages as read
        thread.mark_as_read(self.request.user)
        
        # Get the other participant
        if thread.sender == self.request.user:
            context['other_user'] = thread.recipient
        else:
            context['other_user'] = thread.sender
        
        context['messages'] = thread.messages.all().order_by('created_at')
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
        if recipient_id and request.user.is_authenticated:
            try:
                recipient = User.objects.get(id=recipient_id, is_active=True)
                
                # Check if thread already exists between these users
                existing_thread = Thread.objects.filter(
                    Q(sender=request.user, recipient=recipient) |
                    Q(sender=recipient, recipient=request.user),
                    is_active=True
                ).first()
                
                if existing_thread:
                    # Thread exists, redirect to inbox with thread selected
                    return redirect(f"{reverse_lazy('messaging:inbox')}?thread={existing_thread.pk}")
                    
            except User.DoesNotExist:
                pass  # Continue to normal compose view if recipient not found
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'New Message'
        context['users'] = User.objects.filter(
            is_active=True
        ).exclude(id=self.request.user.id).order_by('username')
        
        # Pre-fill recipient if provided
        recipient_id = self.request.GET.get('recipient')
        if recipient_id:
            try:
                context['recipient'] = User.objects.get(id=recipient_id)
            except User.DoesNotExist:
                pass
        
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
        
        # Check if thread already exists between these users
        existing_thread = Thread.objects.filter(
            Q(sender=self.request.user, recipient=recipient) |
            Q(sender=recipient, recipient=self.request.user),
            is_active=True
        ).first()
        
        if existing_thread:
            # Thread exists, create message and redirect to inbox with thread selected
            Message.objects.create(
                thread=existing_thread,
                sender=self.request.user,
                content=form.cleaned_data['content']
            )
            return redirect(f"{reverse_lazy('messaging:inbox')}?thread={existing_thread.pk}")
        
        # No existing thread, create new one
        form.instance.recipient = recipient
        response = super().form_valid(form)
        
        # Create the initial message
        Message.objects.create(
            thread=self.object,
            sender=self.request.user,
            content=form.cleaned_data['content']
        )
        
        # Redirect to inbox with the new thread selected
        return redirect(f"{reverse_lazy('messaging:inbox')}?thread={self.object.pk}")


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
        'message_id': message.id,
        'content': message.content,
        'created_at': message.created_at.strftime('%H:%M'),
        'sender': message.sender.username
    })


@login_required
def search_users(request):
    """Search for users to start a conversation with"""
    query = request.GET.get('q', '').strip()
    users = []
    
    if query:
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query),
            is_active=True
        ).select_related('profile').exclude(id=request.user.id).order_by('username')[:10]
    
    user_data = []
    for user in users:
        avatar_url = None
        try:
            if hasattr(user, 'profile') and user.profile.profile_picture:
                avatar_url = user.profile.profile_picture.url
        except:
            pass
        
        user_data.append({
            'id': user.id,
            'username': user.username,
            'full_name': user.get_full_name() or user.username,
            'email': user.email,
            'avatar_url': avatar_url,
            'is_agent': user.is_agent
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
