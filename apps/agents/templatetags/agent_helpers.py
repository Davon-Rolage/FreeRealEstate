from django import template
from django.templatetags.static import static

register = template.Library()

@register.filter
def agent_avatar(agent):
    """Return agent profile picture from unified Profile model, or default avatar"""
    # First, try to get profile picture from the unified Profile model
    try:
        if hasattr(agent, 'user') and hasattr(agent.user, 'profile'):
            profile = agent.user.profile
            if profile.profile_picture:
                return profile.profile_picture.url
    except Exception:
        pass
    
    # Fallback to agent's own profile_picture (legacy)
    if agent.profile_picture:
        return agent.profile_picture.url
    
    # Final fallback to static avatar based on agent ID
    agent_num = agent.id % 16 + 1  # Cycle through 16 avatars
    return static(f'images/agents/agent{agent_num}.png')
