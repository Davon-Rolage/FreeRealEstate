from django import template
from django.templatetags.static import static
import os

register = template.Library()

@register.filter
def agent_avatar(agent):
    """Return agent profile picture or default avatar based on agent ID"""
    if agent.profile_picture and agent.profile_picture.url:
        return agent.profile_picture.url
    
    # Fallback to static avatar based on agent ID
    agent_num = agent.id % 16 + 1  # Cycle through 16 avatars
    return static(f'images/agents/agent{agent_num}.png')
