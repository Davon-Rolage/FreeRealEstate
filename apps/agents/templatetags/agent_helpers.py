from django import template
from django.templatetags.static import static

register = template.Library()

@register.filter
def agent_avatar(user_or_agent):
    """Return agent profile picture from unified Profile model, or default avatar"""
    # Handle User object
    if hasattr(user_or_agent, 'profile'):
        # It's a User object, get profile picture from Profile model
        if user_or_agent.profile.profile_picture:
            return user_or_agent.profile.profile_picture.url
        # Check if user has agent profile
        if hasattr(user_or_agent, 'agent_profile') and user_or_agent.agent_profile:
            agent_num = user_or_agent.agent_profile.id % 16 + 1
        else:
            agent_num = user_or_agent.id % 16 + 1
    # Handle AgentProfile object
    else:
        # First, try to get profile picture from the unified Profile model
        try:
            if hasattr(user_or_agent, 'user') and hasattr(user_or_agent.user, 'profile'):
                profile = user_or_agent.user.profile
                if profile.profile_picture:
                    return profile.profile_picture.url
        except Exception: # pragma: no cover
            pass
        
        agent_num = user_or_agent.id % 16 + 1
    
    # Final fallback to static avatar based on ID
    return static(f'images/agents/agent{agent_num}.png')
