from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.agents.models import Agency, AgentProfile

User = get_user_model()

class Command(BaseCommand):
    help = 'Create an agency with name "admin" and assign it to user "admin"'

    def handle(self, *args, **options):
        try:
            # Get or create the admin user
            admin_user, created = User.objects.get_or_create(
                username='admin',
                defaults={
                    'email': 'admin@example.com',
                    'is_superuser': True,
                    'is_staff': True,
                    'is_agent': True,
                }
            )
            
            if created:
                admin_user.set_password('admin123')
                admin_user.save()
                self.stdout.write(self.style.SUCCESS('Created admin user with password: admin123'))
            else:
                self.stdout.write(self.style.WARNING('Admin user already exists'))

            # Create the agency
            agency, created = Agency.objects.get_or_create(
                name='admin',
                defaults={
                    'description': '',
                    'address': '',
                    'phone': '',
                    'email': 'admin@example.com',
                    'website': '',
                    'license_number': '',
                    'is_active': True,
                }
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS('Created agency: admin'))
            else:
                self.stdout.write(self.style.WARNING('Agency "admin" already exists'))

            # Create or update agent profile for admin user
            agent_profile, created = AgentProfile.objects.get_or_create(
                user=admin_user,
                defaults={
                    'agency': agency,
                    'license_number': '',
                    'specialties': '',
                    'years_of_experience': 0,
                    'bio': '',
                    'languages': '',
                    'phone': '',
                    'social_links': '',
                    'is_verified': True,
                }
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS('Created agent profile for admin user'))
            else:
                # Update existing profile to ensure it's linked to the agency
                agent_profile.agency = agency
                agent_profile.is_verified = True
                agent_profile.save()
                self.stdout.write(self.style.WARNING('Updated existing agent profile for admin user'))

            self.stdout.write(self.style.SUCCESS('✅ Agency "admin" created and assigned to user "admin" successfully!'))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error: {str(e)}'))
