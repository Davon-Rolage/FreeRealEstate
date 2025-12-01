from django import forms
from django.contrib.auth import get_user_model
from .models import Thread, Message

User = get_user_model()


class ComposeForm(forms.ModelForm):
    """Form for composing a new message"""
    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Type your message here...',
            'class': 'form-control'
        }),
        label='Message'
    )
    
    class Meta:
        model = Thread
        fields = []  # No fields - recipient is handled via JavaScript


class MessageForm(forms.ModelForm):
    """Form for sending a message in an existing thread"""
    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Type your message...',
            'class': 'form-control',
            'id': 'message-input'
        }),
        label='Message'
    )
    
    class Meta:
        model = Message
        fields = ['content']
