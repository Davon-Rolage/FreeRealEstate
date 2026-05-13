from celery import shared_task
import time
import os
import subprocess
from datetime import datetime, timedelta
import logging

from django.conf import settings
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

@shared_task
def add_numbers(x, y):
    """Simple test task that adds two numbers."""
    time.sleep(2)  # Simulate some work
    result = x + y
    print(f"Task completed: {x} + {y} = {result}")
    return result

@shared_task
def test_redis_connection():
    """Test task to verify Redis connection."""
    from django.conf import settings
    return f"Connected to Redis at: {settings.CELERY_BROKER_URL}"

@shared_task
def log_heartbeat():
    return "Heartbeat logged at", datetime.now()


@shared_task
def backup_database():
    """
    Create a backup of the PostgreSQL database using pg_dump.
    Keeps 7 daily + 4 weekly + 3 monthly backups (rolling retention).
    """
    try:
        # Get database settings
        db_name = settings.DATABASES['default']['NAME']
        db_user = settings.DATABASES['default']['USER']
        db_host = settings.DATABASES['default'].get('HOST', 'localhost')
        db_port = settings.DATABASES['default'].get('PORT', '5432')
        db_password = settings.DATABASES['default'].get('PASSWORD', '')
        
        # Create backup directory if it doesn't exist
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        os.makedirs(backup_dir, exist_ok=True)
        
        # Generate timestamp for backup filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f'backup_{timestamp}.sql'
        backup_path = os.path.join(backup_dir, backup_filename)
        
        # Set environment variables for pg_dump
        env = os.environ.copy()
        if db_password:
            env['PGPASSWORD'] = db_password
        
        # Run pg_dump command
        command = [
            'pg_dump',
            '-h', db_host,
            '-p', str(db_port),
            '-U', db_user,
            '-d', db_name,
            '-f', backup_path,
            '--no-password',
            '--verbose'
        ]
        
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info(f"Database backup created successfully: {backup_path}")
            cleanup_old_backups(backup_dir)
            return f"Backup created: {backup_filename}"
        else:
            logger.error(f"Backup failed: {result.stderr}")
            raise Exception(f"Backup failed: {result.stderr}")
            
    except Exception as e:
        logger.error(f"Database backup error: {str(e)}")
        raise


def cleanup_old_backups(backup_dir):
    """
    Clean up old backups maintaining retention policy:
    - Keep 7 daily backups
    - Keep 4 weekly backups (from Sundays)
    - Keep 3 monthly backups (first of each month)
    """
    import glob
    
    try:
        # Get all backup files
        backup_files = glob.glob(os.path.join(backup_dir, 'backup_*.sql'))
        backup_files.sort(reverse=True)  # Sort by date (newest first)
        
        daily_kept = 0
        weekly_kept = 0
        monthly_kept = 0
        
        for backup_file in backup_files:
            # Extract date from filename
            filename = os.path.basename(backup_file)
            date_str = filename.replace('backup_', '').replace('.sql', '')
            backup_date = datetime.strptime(date_str, '%Y%m%d_%H%M%S')
            
            # Always keep the newest backup
            if backup_file == backup_files[0]:
                continue
                
            # Check if it's a monthly backup (first day of month)
            is_monthly = backup_date.day == 1
            # Check if it's a weekly backup (Sunday)
            is_weekly = backup_date.weekday() == 6  # Sunday is 6
            
            # Decide whether to keep based on retention policy
            if is_monthly and monthly_kept < 3:
                monthly_kept += 1
                continue
            elif is_weekly and weekly_kept < 4:
                weekly_kept += 1
                continue
            elif daily_kept < 7:
                daily_kept += 1
                continue
            else:
                # Delete old backup
                os.remove(backup_file)
                logger.info(f"Deleted old backup: {filename}")
                
    except Exception as e:
        logger.error(f"Error cleaning up old backups: {str(e)}")


@shared_task
def cleanup_expired_tokens():
    """
    Clean up expired verification tokens and password reset tokens.
    Recommended schedule: Every 6 hours (4 times daily)
    """
    from apps.accounts.models import User
    
    try:
        # Clean up expired email verification tokens
        expired_time = timezone.now() - timedelta(hours=24)
        
        # Find users with unverified accounts older than 24 hours
        unverified_users = User.objects.filter(
            is_active=False,
            date_joined__lt=expired_time
        )
        
        count = unverified_users.count()
        unverified_users.delete()
        
        logger.info(f"Cleaned up {count} expired unverified user accounts")
        
        # Note: Django's default_token_generator doesn't store tokens in the database
        # They are based on timestamp and user's password hash, so they expire automatically
        # If you're using a custom token model, add cleanup logic here
        
        return f"Cleaned up {count} expired accounts"

    except Exception as e:
        logger.error(f"Error cleaning up expired tokens: {str(e)}")
        raise


@shared_task
def send_saved_search_alerts():
    """
    Send email alerts for new listings matching saved searches.
    Runs daily to check for new listings since last alert.
    """
    from apps.search.models import SavedSearch
    from apps.listings.models import Listing
    from django.db.models import Q
    
    logger.info("Starting saved search alerts task")
    
    # Get all saved searches with email alerts enabled
    saved_searches = SavedSearch.objects.filter(email_alerts=True)
    
    alerts_sent = 0
    for search in saved_searches:
        try:
            # Get search parameters from the saved search
            search_params = search.search_params.get('search_params', {}) if isinstance(search.search_params, dict) else search.search_params
            
            # Build query for matching listings
            queryset = Listing.objects.filter(is_active=True, is_public=True)
            
            # Filter by creation date - only new listings since last alert
            if search.last_alert_sent:
                queryset = queryset.filter(created_at__gt=search.last_alert_sent)
            
            # Apply search filters
            if search_params:
                # Location filter
                location = search_params.get('search') or search_params.get('location') or search_params.get('keywords')
                if location:
                    if isinstance(location, list):
                        queryset = queryset.filter(Q(city__in=location) | Q(state__in=location))
                    else:
                        queryset = queryset.filter(Q(city__icontains=location) | Q(state__icontains=location))
                
                # Property type filter
                property_types = search_params.get('property_type')
                if property_types:
                    if isinstance(property_types, list):
                        queryset = queryset.filter(property_type__id__in=property_types)
                    else:
                        queryset = queryset.filter(property_type__id=property_types)
                
                # Price filter
                min_price = search_params.get('min_sale_price') or search_params.get('min_price')
                max_price = search_params.get('max_sale_price') or search_params.get('max_price')
                if min_price:
                    queryset = queryset.filter(sale_price__gte=min_price)
                if max_price:
                    queryset = queryset.filter(sale_price__lte=max_price)
                
                # Bedrooms filter
                bedrooms = search_params.get('bedrooms')
                if bedrooms:
                    queryset = queryset.filter(bedrooms__gte=bedrooms)
                
                # Availability filter
                availability = search_params.get('availability')
                if availability:
                    if isinstance(availability, list):
                        queryset = queryset.filter(availability__id__in=availability)
                    else:
                        queryset = queryset.filter(availability__id=availability)
            
            # Get matching listings
            listings = queryset.order_by('-created_at')[:10]  # Limit to 10 newest listings
            
            if listings:
                # Send email
                context = {
                    'user': search.user,
                    'search': search,
                    'listings': listings,
                    'site_url': settings.SITE_URL if hasattr(settings, 'SITE_URL') else 'http://127.0.0.1:8000'
                }
                
                html_message = render_to_string('email/saved_search_alert.html', context)
                text_message = render_to_string('email/saved_search_alert.txt', context)
                
                send_mail(
                    subject=f'New Property Listings: {search.name}',
                    message=text_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[search.user.email],
                    html_message=html_message,
                    fail_silently=False
                )
                
                # Update last_alert_sent timestamp
                search.last_alert_sent = timezone.now()
                search.save()
                
                alerts_sent += 1
                logger.info(f"Sent alert for search '{search.name}' to {search.user.email}")
            
        except Exception as e:
            logger.error(f"Error sending alert for search {search.id}: {str(e)}")
            continue
    
    logger.info(f"Completed saved search alerts task. Sent {alerts_sent} alerts.")
    return f"Sent {alerts_sent} saved search alerts"


@shared_task(bind=True, max_retries=3)
def process_listing_image(self, image_id):
    """
    Process a listing image asynchronously by generating all ImageSpecField caches.
    """
    try:
        from apps.listings.models import ListingImage
        
        # Get the image instance
        image = ListingImage.objects.get(pk=image_id)
        
        # Update status to processing
        image.processing_status = ListingImage.PROCESSING_PENDING
        image.save(update_fields=['processing_status'])
        
        # Generate all image specs to cache them
        specs_to_generate = [
            'thumbnail', 'medium', 'large',
            'thumbnail_webp', 'medium_webp', 'large_webp'
        ]
        
        for spec_name in specs_to_generate:
            spec = getattr(image, spec_name)
            # Access the spec to trigger its generation
            _ = spec.url
        
        # Update status to complete
        image.processing_status = ListingImage.PROCESSING_COMPLETE
        image.save(update_fields=['processing_status'])
        
        logger.info(f"Successfully processed image {image_id}")
        return f"Image {image_id} processed successfully"
        
    except ListingImage.DoesNotExist:
        logger.error(f"Image {image_id} does not exist")
        return f"Image {image_id} does not exist"
        
    except Exception as exc:
        logger.error(f"Error processing image {image_id}: {str(exc)}")
        
        # Update status to error if we can get the instance
        try:
            image = ListingImage.objects.get(pk=image_id)
            image.processing_status = ListingImage.PROCESSING_ERROR
            image.save(update_fields=['processing_status'])
        except:
            pass
        
        # Retry with exponential backoff
        if self.request.retries < self.max_retries:
            countdown = 2 ** self.request.retries
            raise self.retry(exc=exc, countdown=countdown)
        
        return f"Failed to process image {image_id}: {str(exc)}"


@shared_task
def process_batch_listing_images(image_ids):
    """
    Process multiple listing images in parallel using Celery group.
    """
    from celery import group
    
    # Create a group of tasks to run in parallel
    job = group(process_listing_image.s(image_id) for image_id in image_ids)
    result = job.apply_async()
    
    return f"Started batch processing for {len(image_ids)} images"
