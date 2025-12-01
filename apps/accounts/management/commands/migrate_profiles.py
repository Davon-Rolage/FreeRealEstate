"""
Data migration script to merge UserProfile and AgentProfile into unified Profile model.

Run this script after creating the new Profile model and before removing old models.
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from apps.accounts.models import User, Profile, UserProfile
from apps.agents.models import AgentProfile


class Command(BaseCommand):
    help = 'Migrate existing UserProfile and AgentProfile data to unified Profile model'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be migrated without actually doing it',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write("DRY RUN - No changes will be made")
        
        total_users = User.objects.count()
        migrated_count = 0
        skipped_count = 0
        error_count = 0

        self.stdout.write(f"Starting migration for {total_users} users...")
        
        with transaction.atomic():
            for i, user in enumerate(User.objects.all(), 1):
                try:
                    # Check if user already has a unified profile
                    if hasattr(user, 'profile'):
                        self.stdout.write(f"[OK] User {user.email} already has unified profile, skipping")
                        skipped_count += 1
                        continue

                    # Create new unified profile
                    profile = Profile(user=user)
                    
                    # Migrate from UserProfile if exists
                    if hasattr(user, 'userprofile_old'):
                        old_profile = user.userprofile_old
                        profile.preferred_language = old_profile.preferred_language
                        profile.email_notifications = old_profile.email_notifications
                        profile.push_notifications = old_profile.push_notifications
                        profile.saved_searches = old_profile.saved_searches
                        self.stdout.write(f"  -> Migrated UserProfile data for {user.email}")
                    
                    # Note: User model fields (profile_picture, bio, location, website) 
                    # were moved to Profile model, so we don't need to migrate them from User
                    
                    # Migrate from AgentProfile if exists
                    if hasattr(user, 'agent_profile'):
                        agent_profile = user.agent_profile
                        profile.license_number = agent_profile.license_number
                        profile.agency = agent_profile.agency
                        profile.bio = profile.bio or agent_profile.bio  # Prefer agent bio
                        profile.phone = profile.phone or agent_profile.phone  # Prefer agent phone
                        if agent_profile.profile_picture:
                            profile.profile_picture = agent_profile.profile_picture
                        profile.is_verified_agent = agent_profile.is_verified
                        profile.verification_documents = agent_profile.verification_documents
                        profile.years_of_experience = agent_profile.years_of_experience
                        profile.specialties = agent_profile.specialties
                        profile.languages = agent_profile.languages
                        profile.service_areas = agent_profile.service_areas
                        profile.average_rating = agent_profile.average_rating
                        profile.total_sales = agent_profile.total_sales
                        profile.commission_rate = agent_profile.commission_rate
                        profile.social_links = agent_profile.social_links
                        self.stdout.write(f"  -> Migrated AgentProfile data for {user.email}")
                    
                    # Only save if not dry run
                    if not dry_run:
                        profile.save()
                    
                    migrated_count += 1
                    self.stdout.write(f"[DONE] ({i}/{total_users}) Migrated profile for {user.email}")
                    
                except Exception as e:
                    error_count += 1
                    self.stdout.write(
                        f"[ERROR] Error migrating {user.email}: {str(e)}"
                    )
        
        # Summary
        self.stdout.write("=" * 50)
        self.stdout.write("MIGRATION SUMMARY:")
        self.stdout.write(f"Total users: {total_users}")
        self.stdout.write(f"Successfully migrated: {migrated_count}")
        self.stdout.write(f"Skipped (already exists): {skipped_count}")
        self.stdout.write(f"Errors: {error_count}")
        
        if dry_run:
            self.stdout.write("\nDRY RUN COMPLETED - No changes made")
            self.stdout.write("Run without --dry-run to perform actual migration")
        else:
            self.stdout.write("\nMIGRATION COMPLETED")
            
            # Next steps
            self.stdout.write("\nNEXT STEPS:")
            self.stdout.write("1. Test the new profiles work correctly")
            self.stdout.write("2. Update views and templates to use unified profile")
            self.stdout.write("3. Remove old UserProfile and AgentProfile models")
            self.stdout.write("4. Clean up any unused imports")
