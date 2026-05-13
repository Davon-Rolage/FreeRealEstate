from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from apps.agents.models import AgentVerificationRequest


class Command(BaseCommand):
    help = 'Create the agency_moderators group with necessary permissions'

    def handle(self, *args, **options):
        # Create the agency_moderators group
        group, created = Group.objects.get_or_create(name='agency_moderators')
        
        if created:
            self.stdout.write(self.style.SUCCESS('Successfully created agency_moderators group'))
        else:
            self.stdout.write(self.style.WARNING('agency_moderators group already exists'))
        
        # Add permissions for managing agent verification requests
        content_type = ContentType.objects.get_for_model(AgentVerificationRequest)
        permissions = Permission.objects.filter(
            content_type=content_type,
            codename__in=['view_agentverificationrequest', 'change_agentverificationrequest']
        )
        
        for permission in permissions:
            group.permissions.add(permission)
        
        # Add permission to view agent profiles
        agent_content_type = ContentType.objects.get_for_model(AgentVerificationRequest)
        agent_permissions = Permission.objects.filter(
            content_type=agent_content_type,
            codename__in=['view_agentprofile']
        )
        
        for permission in agent_permissions:
            group.permissions.add(permission)
        
        self.stdout.write(
            self.style.SUCCESS(f'Added {len(permissions)} verification permissions to agency_moderators group')
        )
        
        # List current members
        users = group.user_set.all()
        if users:
            self.stdout.write(f'Current agency_moderators: {", ".join([u.username for u in users])}')
        else:
            self.stdout.write('No users in agency_moderators group yet. Add users with:')
            self.stdout.write('  python manage.py shell')
            self.stdout.write('  >>> from django.contrib.auth.models import Group, User')
            self.stdout.write('  >>> agency_moderators = Group.objects.get(name="agency_moderators")')
            self.stdout.write('  >>> agency_moderators.user_set.add(User.objects.get(username="admin"))')
