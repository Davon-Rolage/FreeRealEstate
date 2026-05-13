import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from django.core.cache import cache
from django.core.exceptions import ValidationError

from .rate_limiter import is_rate_limited, get_rate_limit_key


class ChatConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time messaging"""
    
    async def connect(self):
        self.user = self.scope['user']

        # Support token-based auth for mobile/API clients
        if not self.user.is_authenticated:
            self.user = await self.authenticate_token()

        if not self.user or not self.user.is_authenticated:
            await self.close()
            return

        self.thread_id = self.scope['url_route']['kwargs']['thread_id']
        self.room_group_name = f'chat_{self.thread_id}'

        # Verify user has access to this thread
        has_access = await self.check_thread_access()
        if not has_access:
            await self.close()
            return

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()
    
    async def disconnect(self, close_code):
        # Leave room group
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data):
        """Receive message from WebSocket"""
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON'
            }))
            return

        message_type = data.get('type', 'chat_message')

        if message_type == 'chat_message':
            content = data.get('content', '').strip()
            if not content:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': 'Message content cannot be empty'
                }))
                return
            if len(content) > 2000:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': 'Message content exceeds 2000 characters'
                }))
                return

            # Rate limit: 60 messages per minute per user via WebSocket
            rate_key = get_rate_limit_key('ws_msg_send', str(self.user.id))
            if is_rate_limited(rate_key, limit=60, window=60):
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': 'Rate limit exceeded. Please wait before sending more messages.'
                }))
                return

            # Save message to database
            try:
                message_data = await self.save_message(content)
            except ValidationError as e:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': str(e)
                }))
                return
            except Exception as e:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': 'Failed to save message'
                }))
                return

            # Only broadcast if save succeeded
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': message_data
                }
            )

            # Send notification to recipient's notification channel
            recipient_id = message_data.get('recipient_id')
            if recipient_id and recipient_id != self.user.id:
                await self.channel_layer.group_send(
                    f'user_{recipient_id}_notifications',
                    {
                        'type': 'new_message_notification',
                        'thread_id': message_data['thread_id'],
                        'message': {
                            'id': message_data['id'],
                            'content': message_data['content'],
                            'created_at': message_data['created_at'],
                        },
                        'sender': {
                            'id': self.user.id,
                            'username': self.user.username,
                            'avatar': message_data.get('sender_avatar'),
                        }
                    }
                )

        elif message_type == 'typing':
            # Broadcast typing indicator
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'typing_indicator',
                    'user_id': self.user.id,
                    'username': self.user.username,
                    'is_typing': data.get('is_typing', False)
                }
            )

        elif message_type == 'mark_read':
            await self.mark_messages_read()

        elif message_type == 'message_deleted':
            message_id = data.get('message_id')
            if message_id:
                # Broadcast deletion to other users in the thread
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'message_deleted',
                        'message_id': message_id,
                        'deleted_by': self.user.id
                    }
                )
    
    async def chat_message(self, event):
        """Send message to WebSocket"""
        message = event['message']
        
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': message
        }))
    
    async def typing_indicator(self, event):
        """Send typing indicator to WebSocket"""
        # Don't send typing indicator to the user who is typing
        if event['user_id'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'typing',
                'username': event['username'],
                'is_typing': event['is_typing']
            }))
    
    async def message_deleted(self, event):
        """Send message deletion notification to WebSocket"""
        # Don't send to the user who deleted the message
        if event['deleted_by'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'message_deleted',
                'message_id': event['message_id']
            }))
    
    @database_sync_to_async
    def authenticate_token(self):
        """Authenticate via token query param for mobile/API clients."""
        from django.contrib.auth.models import AnonymousUser
        from rest_framework.authtoken.models import Token

        query_string = self.scope.get('query_string', b'').decode()
        if not query_string:
            return AnonymousUser()

        params = {}
        for param in query_string.split('&'):
            if '=' in param:
                key, value = param.split('=', 1)
                params[key] = value

        token_key = params.get('token')
        if not token_key:
            return AnonymousUser()

        try:
            token = Token.objects.select_related('user').get(key=token_key)
            if token.user.is_active:
                return token.user
        except Token.DoesNotExist:
            pass
        return AnonymousUser()

    @database_sync_to_async
    def check_thread_access(self):
        """Check if user has access to this thread"""
        from .models import Thread
        try:
            thread = Thread.objects.get(id=self.thread_id, is_active=True)
            if thread.sender == self.user:
                return not thread.deleted_by_sender
            elif thread.recipient == self.user:
                return not thread.deleted_by_recipient
            return False
        except Thread.DoesNotExist:
            return False
    
    @database_sync_to_async
    def save_message(self, content):
        """Save message to database and return message data"""
        from .models import Thread, Message
        
        thread = Thread.objects.get(id=self.thread_id)
        message = Message.objects.create(
            thread=thread,
            sender=self.user,
            content=content
        )
        
        # Get avatar URL using unified logic
        avatar_url = None
        try:
            if hasattr(self.user, 'profile') and self.user.profile.profile_picture:
                avatar_url = self.user.profile.profile_picture.url
            else:
                # Fallback to consistent default avatar
                from django.templatetags.static import static
                if self.user.username:
                    username_num = sum(ord(c) for c in self.user.username) % 16 + 1
                    avatar_url = static(f'images/agents/agent{username_num}.png')
                else:
                    avatar_url = static('images/agents/agent1.png')
        except (AttributeError, ValueError):
            avatar_url = None
        
        # Determine recipient
        recipient = thread.recipient if thread.sender == self.user else thread.sender
        
        # Determine if sender can still delete for everyone (within 24h)
        from datetime import timedelta
        can_delete_for_both = (timezone.now() - message.created_at) < timedelta(days=1)

        return {
            'id': message.id,
            'content': message.content,
            'sender_id': self.user.id,
            'sender_username': self.user.username,
            'sender_avatar': avatar_url,
            'recipient_id': recipient.id,
            'thread_id': thread.id,
            'created_at': message.created_at.strftime('%H:%M'),
            'created_at_full': message.created_at.isoformat(),
            'created_at_iso': message.created_at.isoformat(),
            'is_read': False,
            'can_delete_for_both': can_delete_for_both,
        }
    
    @database_sync_to_async
    def mark_messages_read(self):
        """Mark all messages in thread as read for current user"""
        from .models import Thread
        try:
            thread = Thread.objects.get(id=self.thread_id)
            thread.mark_as_read(self.user)
        except Thread.DoesNotExist:
            pass


class UserNotificationConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for user-level notifications (new messages in any thread)"""
    
    async def connect(self):
        self.user = self.scope['user']
        
        if not self.user.is_authenticated:
            await self.close()
            return
        
        self.room_group_name = f'user_{self.user.id}_notifications'
        
        # Join user's notification group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
    
    async def new_message_notification(self, event):
        """Send new message notification to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'new_message',
            'thread_id': event['thread_id'],
            'message': event['message'],
            'sender': event['sender']
        }))
