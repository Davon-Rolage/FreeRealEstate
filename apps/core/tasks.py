from celery import shared_task
import time
import os
import subprocess
from datetime import datetime, timedelta
import logging

from django.conf import settings
from django.utils import timezone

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
