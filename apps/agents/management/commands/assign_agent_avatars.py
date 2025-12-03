from django.core.management.base import BaseCommand
from django.core.files import File
from apps.agents.models import AgentProfile
import os
from django.conf import settings

class Command(BaseCommand):
    help = 'Assign avatar images to agents based on their ID'

    def handle(self, *args, **options):
        agents = AgentProfile.objects.all().order_by('id')
        
        for agent in agents:
            # Get agent number (1-based)
            agent_num = agent.id
            
            # Construct avatar path
            avatar_path = os.path.join(
                settings.STATIC_ROOT if hasattr(settings, 'STATIC_ROOT') else settings.BASE_DIR,
                'static', 'images', 'agents', f'agent{agent_num}.png'
            )
            
            # If static_root doesn't have the file, try base_dir
            if not os.path.exists(avatar_path):
                avatar_path = os.path.join(
                    settings.BASE_DIR,
                    'static', 'images', 'agents', f'agent{agent_num}.png'
                )
            
            # If avatar exists, assign it to agent
            if os.path.exists(avatar_path):
                with open(avatar_path, 'rb') as avatar_file:
                    agent.profile_picture.save(
                        f'agent_{agent.id}_avatar.png',
                        File(avatar_file),
                        save=True
                    )
                self.stdout.write(
                    self.style.SUCCESS(f'Assigned avatar to agent {agent.id}: {agent.user.username}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'No avatar found for agent {agent.id}: {agent.user.username}')
                )
        
        self.stdout.write(self.style.SUCCESS('Avatar assignment completed!'))
