# Celery Tasks Documentation

This document outlines all Celery tasks available in the FreeRealEstate application.

## Email Notification Tasks

### Property Inquiry Notifications

#### `notify_agent_of_inquiry_task`
- **Purpose**: Sends email notification to agent when someone inquires about their property
- **Parameters**:
  - `agent_user_id`: ID of the agent/property owner
  - `sender_user_id`: ID of the person making the inquiry
  - `message`: The inquiry message content
  - `thread_id`: Message thread ID (optional)
  - `listing_id`: Property listing ID (optional)
- **Triggers**: Automatically called when a user submits a property inquiry from the listing detail page

#### `notify_user_inquiry_receipt_task`
- **Purpose**: Sends confirmation email to user after they submit a property inquiry
- **Parameters**:
  - `user_id`: ID of the user who made the inquiry
  - `agent_user_id`: ID of the agent/property owner
  - `message`: The inquiry message content
  - `thread_id`: Message thread ID (optional)
  - `listing_id`: Property listing ID (optional)
- **Triggers**: Automatically called when a user submits a property inquiry from the listing detail page

### Other Email Tasks

#### `send_verification_email_task`
- **Purpose**: Sends email verification link to new users
- **Triggers**: Called during user registration

#### `send_welcome_email_task`
- **Purpose**: Sends welcome email to newly verified users
- **Triggers**: Called after email verification is completed

#### `send_contact_form_email_task`
- **Purpose**: Sends contact form submissions to site administrators
- **Triggers**: Called when contact form is submitted

#### `send_password_reset_email_task`
- **Purpose**: Sends password reset link to users
- **Triggers**: Called when user requests password reset

## Maintenance Tasks

### `optimize_property_images`
- **Purpose**: Optimizes all property images by:
  - Converting to RGB format
  - Resizing large images (max 1920x1080)
  - Compressing JPEGs to 85% quality
- **Schedule**: Run weekly or monthly
- **Usage**: `python manage.py run_maintenance --task=images`

### `update_property_index`
- **Purpose**: Updates full-text search index for all active listings
- **Details**: Populates the `search_text` field with title, description, address, and city
- **Schedule**: Run daily
- **Usage**: `python manage.py run_maintenance --task=index`

### `track_view_counts`
- **Purpose**: Aggregates and updates view counts from analytics data
- **Schedule**: Run daily
- **Usage**: `python manage.py run_maintenance --task=views`

### `cleanup_old_data`
- **Purpose**: Cleans up old data:
  - Deletes notifications older than 90 days
  - Deletes email notifications older than 90 days
  - Deletes expired sessions
  - Deletes soft-deleted listings older than 30 days
- **Schedule**: Run weekly
- **Usage**: `python manage.py run_maintenance --task=cleanup`

### `create_backup`
- **Purpose**: Creates compressed database backup
- **Details**:
  - Supports PostgreSQL and MySQL/MariaDB
  - Compresses backups with gzip
  - Keeps only the last 7 backups
- **Schedule**: Run daily
- **Usage**: `python manage.py run_maintenance --task=backup`
- **Configuration**: Set `BACKUP_DIR` in settings.py (default: `/tmp/backups`)

### `generate_sitemap`
- **Purpose**: Generates XML sitemap for SEO
- **Details**:
  - Includes all active listings and agents
  - Saves to `STATIC_ROOT/sitemap.xml`
  - Automatically submits to Google and Bing
- **Schedule**: Run daily
- **Usage**: `python manage.py run_maintenance --task=sitemap`

## Running Maintenance Tasks

### Individual Tasks
```bash
# Run specific maintenance task
python manage.py run_maintenance --task=images
python manage.py run_maintenance --task=index
python manage.py run_maintenance --task=views
python manage.py run_maintenance --task=cleanup
python manage.py run_maintenance --task=backup
python manage.py run_maintenance --task=sitemap
```

### All Tasks
```bash
# Run all maintenance tasks
python manage.py run_maintenance --task=all
```

## Setting Up Celery Beat for Automatic Scheduling

Add to your `settings.py`:

```python
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    # Daily tasks
    'update-property-index': {
        'task': 'apps.notifications.tasks.update_property_index',
        'schedule': crontab(hour=2, minute=0),  # 2:00 AM daily
    },
    'track-view-counts': {
        'task': 'apps.notifications.tasks.track_view_counts',
        'schedule': crontab(hour=3, minute=0),  # 3:00 AM daily
    },
    'create-backup': {
        'task': 'apps.notifications.tasks.create_backup',
        'schedule': crontab(hour=4, minute=0),  # 4:00 AM daily
    },
    'generate-sitemap': {
        'task': 'apps.notifications.tasks.generate_sitemap',
        'schedule': crontab(hour=5, minute=0),  # 5:00 AM daily
    },
    
    # Weekly tasks
    'cleanup-old-data': {
        'task': 'apps.notifications.tasks.cleanup_old_data',
        'schedule': crontab(hour=1, minute=0, day_of_week=0),  # Sunday 1:00 AM
    },
    'optimize-images': {
        'task': 'apps.notifications.tasks.optimize_property_images',
        'schedule': crontab(hour=0, minute=0, day_of_week=0),  # Sunday 12:00 AM
    },
}
```

## Starting Celery

### Development
```bash
# Terminal 1: Start Celery worker
celery -A FreeRealEstate worker -l info

# Terminal 2: Start Celery beat (scheduler)
celery -A FreeRealEstate beat -l info
```

### Production (with Docker)
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f celery-worker
docker-compose logs -f celery-beat
```

## Monitoring Tasks

### Flower (Celery Monitoring)
```bash
# Install flower
pip install flower

# Start flower
celery -A FreeRealEstate flower

# Access at http://localhost:5555
```

### Task Status
All tasks return status messages that can be monitored:
- Success: Returns descriptive message (e.g., "Optimized 25 images")
- Failure: Tasks will retry up to 3 times with exponential backoff

## Email Templates Required

Ensure these email templates exist in your `templates/emails/` directory:
- `agent_inquiry_notification.html`
- `user_inquiry_confirmation.html`
- `email_verification.html`
- `welcome_email.html`
- `contact_form_email.html`
- `password_reset.html`

## Configuration

Add these settings to your `settings.py`:

```python
# Email settings
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-email@gmail.com'
EMAIL_HOST_PASSWORD = 'your-app-password'
DEFAULT_FROM_EMAIL = 'noreply@yourdomain.com'

# Site URL for email links
SITE_URL = 'https://yourdomain.com'

# Backup directory
BACKUP_DIR = '/var/backups/frealestate'

# Static files (for sitemap)
STATIC_ROOT = '/var/www/static'
```
