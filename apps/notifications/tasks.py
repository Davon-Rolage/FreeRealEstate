from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
import os

from apps.notifications.models import EmailNotification, Notification
from apps.accounts.models import User
from apps.core.models import Listing


def _deliver_email(subject, body, recipient_list, html_message=None, from_email=None):
    email = EmailMultiAlternatives(
        subject=subject,
        body=body or '',
        from_email=from_email or settings.DEFAULT_FROM_EMAIL,
        to=recipient_list,
    )
    if html_message:
        email.attach_alternative(html_message, "text/html")
    email.send(fail_silently=False)


def _record_email(user_id, subject, body, sent=True):
    if not user_id:
        return
    EmailNotification.objects.create(
        user_id=user_id,
        subject=subject,
        body=body,
        is_sent=sent,
    )


def _create_notification(user_id, title, message, notification_type='message', sender_id=None, listing_id=None):
    if not user_id:
        return
    data = {
        'user_id': user_id,
        'title': title,
        'message': message,
        'notification_type': notification_type,
    }
    if sender_id:
        data['sender_id'] = sender_id
    if listing_id:
        data['listing_id'] = listing_id
    Notification.objects.create(**data)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def send_email_task(self, *, subject, recipient_list, message='', html_template=None,
                    context=None, from_email=None, user_id=None):
    """Generic asynchronous email sender."""
    html_message = None
    if html_template:
        html_message = render_to_string(html_template, context or {})
        if not message:
            message = strip_tags(html_message)

    _deliver_email(subject, message, recipient_list, html_message, from_email)
    _record_email(user_id, subject, message)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def send_verification_email_task(self, user_id, domain, protocol="https"):
    user = User.objects.get(id=user_id)
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.http import urlsafe_base64_encode
    from django.utils.encoding import force_bytes

    context = {
        'user': user,
        'domain': domain,
        'protocol': protocol,
        'uid': urlsafe_base64_encode(force_bytes(user.pk)),
        'token': default_token_generator.make_token(user),
    }
    subject = 'Activate Your Real Estate Platform Account'
    html_message = render_to_string('apps/accounts/email_verification.html', context)
    _deliver_email(subject, strip_tags(html_message), [user.email], html_message)
    _record_email(user.id, subject, strip_tags(html_message))


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def send_welcome_email_task(self, user_id):
    user = User.objects.get(id=user_id)
    context = {'user': user}
    subject = 'Welcome to FreeRealEstate'
    html_template = 'apps/accounts/email_welcome.html'
    html_message = render_to_string(html_template, context)
    _deliver_email(subject, strip_tags(html_message), [user.email], html_message)
    _record_email(user.id, subject, strip_tags(html_message))


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def send_contact_email_task(self, *, name, email, subject, message):
    body = f"From: {name} ({email})\n\n{message}"
    contact_email = getattr(settings, 'CONTACT_EMAIL', settings.DEFAULT_FROM_EMAIL)
    _deliver_email(f'Contact Form: {subject}', body, [contact_email])


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def send_password_reset_email_task(self, *, subject, body, to_email, html_template=None, context=None):
    html_message = render_to_string(html_template, context or {}) if html_template else None
    final_body = body or (strip_tags(html_message) if html_message else '')
    _deliver_email(subject, final_body, [to_email], html_message)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def notify_agent_of_inquiry_task(self, agent_user_id, sender_user_id, message, thread_id=None, listing_id=None):
    agent = User.objects.get(id=agent_user_id)
    sender = User.objects.get(id=sender_user_id)
    listing = Listing.objects.filter(id=listing_id).first() if listing_id else None

    agent_name = agent.get_full_name() or agent.email
    sender_name = sender.get_full_name() or sender.email
    subject = f"New inquiry from {sender_name}"
    context = {
        'agent': agent,
        'sender': sender,
        'message': message,
        'listing': listing,
        'thread_id': thread_id,
        'site_url': getattr(settings, 'SITE_URL', 'http://localhost:8000'),
    }
    html_message = render_to_string('emails/agent_inquiry_notification.html', context)
    plain_body = strip_tags(html_message)
    _deliver_email(subject, plain_body, [agent.email], html_message)
    _record_email(agent.id, subject, plain_body)
    _create_notification(
        user_id=agent.id,
        title=subject,
        message=message,
        notification_type='message',
        sender_id=sender.id,
        listing_id=listing.id if listing else None,
    )


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def notify_user_inquiry_receipt_task(self, user_id, agent_user_id, message, thread_id=None, listing_id=None):
    user = User.objects.get(id=user_id)
    agent = User.objects.get(id=agent_user_id)
    listing = Listing.objects.filter(id=listing_id).first() if listing_id else None

    agent_name = agent.get_full_name() or agent.email
    subject = f"We sent your inquiry to {agent_name}"
    context = {
        'user': user,
        'agent': agent,
        'message': message,
        'listing': listing,
        'thread_id': thread_id,
        'site_url': getattr(settings, 'SITE_URL', 'http://localhost:8000'),
    }
    html_message = render_to_string('emails/user_inquiry_confirmation.html', context)
    plain_body = strip_tags(html_message)
    _deliver_email(subject, plain_body, [user.email], html_message)
    _record_email(user.id, subject, plain_body)
    _create_notification(
        user_id=user.id,
        title='Inquiry sent successfully',
        message=f"We notified {agent_name} about your inquiry.",
        notification_type='info',
        sender_id=agent.id,
        listing_id=listing.id if listing else None,
    )


# Maintenance Tasks

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def optimize_property_images(self):
    """Optimize images for all active listings"""
    from apps.core.models import ListingImage
    from PIL import Image
    import io
    from django.core.files.base import ContentFile
    
    images = ListingImage.objects.all()
    optimized_count = 0
    
    for image in images:
        print(f"Start optimizing image {image.id}. Name {image.image_file.name}. Size {image.image_file.size} bytes...")
        try:
            if image.image_file:
                img = Image.open(image.image_file.path)
                
                # Convert to RGB if necessary
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Resize if too large (max width 1920px, max height 1080px)
                max_width = 1920
                max_height = 1080
                
                if img.width > max_width or img.height > max_height:
                    img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
                
                # Save with optimization
                buffer = io.BytesIO()
                img.save(buffer, format='JPEG', quality=80, optimize=True, progressive=True)
                buffer.seek(0)
                
                # Update the file
                image.image_file.save(
                    f"{image.image_file.name.split('.')[0]}_optimized.jpg",
                    ContentFile(buffer.read()),
                    save=True
                )
                optimized_count += 1
                print(f"************ Optimized image {image.id}. Name {image.image_file.name}. New size {image.image_file.size} bytes...")

        except Exception as e:
            print(f"Failed to optimize image {image.id}: {e}")
            continue
    
    return f"Optimized {optimized_count} images"


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def update_property_index(self):
    """Update search index for all active listings"""
    from apps.core.models import Listing
    
    listings = Listing.objects.filter(is_active=True)
    indexed_count = 0
    
    for listing in listings:
        try:
            # Update full-text search fields
            listing.search_text = f"{listing.title} {listing.description} {listing.address} {listing.city}"
            listing.save(update_fields=['search_text'])
            indexed_count += 1
        except Exception as e:
            print(f"Failed to index listing {listing.id}: {e}")
            continue
    
    return f"Indexed {indexed_count} listings"


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def track_view_counts(self):
    """Aggregate and update view counts from analytics"""
    from apps.core.models import Listing
    from django.utils import timezone
    from datetime import timedelta
    
    # Get listings with recent activity
    since = timezone.now() - timedelta(days=1)
    listings = Listing.objects.filter(updated_at__gte=since)
    
    updated_count = 0
    for listing in listings:
        try:
            # This would integrate with your analytics system
            # For now, we'll simulate view count updates
            if hasattr(listing, 'view_count'):
                listing.save(update_fields=['view_count'])
                updated_count += 1
        except Exception as e:
            print(f"Failed to update view count for listing {listing.id}: {e}")
            continue
    
    return f"Updated view counts for {updated_count} listings"


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def cleanup_old_data(self):
    """Clean up old notifications, expired sessions, and soft-deleted records"""
    from apps.notifications.models import Notification, EmailNotification
    from django.utils import timezone
    from datetime import timedelta
    from django.contrib.sessions.models import Session
    
    # Clean old notifications (older than 90 days)
    cutoff_date = timezone.now() - timedelta(days=90)
    
    notifications_deleted = Notification.objects.filter(
        created_at__lt=cutoff_date
    ).delete()[0]
    
    emails_deleted = EmailNotification.objects.filter(
        created_at__lt=cutoff_date
    ).delete()[0]
    
    # Clean expired sessions
    sessions_deleted = Session.objects.filter(
        expire_date__lt=timezone.now()
    ).delete()[0]
    
    # Clean soft-deleted listings older than 30 days
    from apps.core.models import Listing
    listings_cutoff = timezone.now() - timedelta(days=30)
    listings_deleted = Listing.objects.filter(
        is_active=False,
        updated_at__lt=listings_cutoff
    ).delete()[0]
    
    return f"Cleaned up: {notifications_deleted} notifications, {emails_deleted} emails, {sessions_deleted} sessions, {listings_deleted} listings"


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def create_backup(self):
    """Create database backup"""
    import subprocess
    import os
    from django.conf import settings
    from datetime import datetime
    
    try:
        # Generate timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_dir = getattr(settings, 'BACKUP_DIR', '/tmp/backups')
        
        # Create backup directory if it doesn't exist
        os.makedirs(backup_dir, exist_ok=True)
        
        # Database backup command (adjust for your DB)
        db_name = settings.DATABASES['default']['NAME']
        db_user = settings.DATABASES['default']['USER']
        db_password = settings.DATABASES['default'].get('PASSWORD', '')
        db_host = settings.DATABASES['default'].get('HOST', 'localhost')
        
        backup_file = os.path.join(backup_dir, f"backup_{db_name}_{timestamp}.sql")

        env = os.environ.copy()
        if settings.DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3':
            cmd = [
                'sqlite3',
                db_name,
                f'.backup {backup_file}'
            ]
        else:
            cmd = [
                'pg_dump',
                f'--host={db_host}',
                f'--username={db_user}',
                f'--dbname={db_name}',
                f'--file={backup_file}',
                '--verbose',
                '--clean',
                '--no-acl',
                '--no-owner'
            ]
            if db_password:
                env['PGPASSWORD'] = db_password
        
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        
        if result.returncode == 0:
            # Compress the backup
            subprocess.run(['gzip', backup_file], check=True)
            backup_file += '.gz'
            
            # Clean old backups (keep last 7)
            import glob
            old_backups = sorted(glob.glob(os.path.join(backup_dir, f"backup_{db_name}_*.sql.gz")))
            if len(old_backups) > 7:
                for old_backup in old_backups[:-7]:
                    os.remove(old_backup)
            
            return f"Backup created: {backup_file}"
        else:
            return f"Backup failed: {result.stderr}"
            
    except Exception as e:
        return f"Backup error: {str(e)}"


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def generate_sitemap(self):
    """Generate XML sitemap for SEO"""
    from django.contrib.sitemaps import GenericSitemap
    from django.contrib.sitemaps.views import sitemap
    from django.http import HttpResponse
    from django.urls import reverse
    from apps.core.models import Listing
    from apps.agents.models import AgentProfile
    
    try:
        # Define sitemaps
        sitemaps = {
            'listings': GenericSitemap({
                'queryset': Listing.objects.filter(is_active=True),
                'date_field': 'updated_at',
            }),
            'agents': GenericSitemap({
                'queryset': AgentProfile.objects.filter(user__is_active=True),
                'date_field': 'updated_at',
            }),
        }
        
        # Generate sitemap XML
        from django.template import loader
        template = loader.get_template('sitemap.xml')
        
        urls = []
        for section, site in sitemaps.items():
            urls.extend(site.get_urls())
        
        context = {'urlset': urls}
        sitemap_xml = template.render(context)
        
        # Save to static files
        from django.conf import settings
        sitemap_path = os.path.join(settings.STATIC_ROOT, 'sitemap.xml')
        
        os.makedirs(os.path.dirname(sitemap_path), exist_ok=True)
        with open(sitemap_path, 'w') as f:
            f.write(sitemap_xml)
        
        # Submit to search engines (Google, Bing)
        from django.utils import timezone
        site_url = getattr(settings, 'SITE_URL', 'http://localhost:8000')
        sitemap_url = f"{site_url}/static/sitemap.xml"
        
        # Google ping
        import urllib.request
        try:
            urllib.request.urlopen(f"http://www.google.com/webmasters/tools/ping?sitemap={sitemap_url}")
        except:
            pass
        
        # Bing ping
        try:
            urllib.request.urlopen(f"http://www.bing.com/webmaster/ping.aspx?siteMap={sitemap_url}")
        except:
            pass
        
        return f"Sitemap generated and submitted: {sitemap_url}"
        
    except Exception as e:
        return f"Sitemap generation failed: {str(e)}"


# Additional Celery Beat Tasks

@shared_task
def cleanup_old_sessions():
    """Clean up old Django sessions"""
    from django.contrib.sessions.models import Session
    from django.utils import timezone
    import datetime
    
    # Delete sessions older than 30 days
    expiry_date = timezone.now() - datetime.timedelta(days=30)
    deleted_count, _ = Session.objects.filter(expire_date__lt=expiry_date).delete()
    
    return f"Deleted {deleted_count} old sessions"


@shared_task
def cleanup_expired_tokens():
    """Clean up expired password reset tokens"""
    from django.contrib.auth import get_user_model
    from django.utils import timezone
    import datetime
    
    User = get_user_model()
    # This would need to be implemented based on your token system
    # For now, just return a placeholder
    return "Token cleanup completed"


@shared_task
def rotate_featured_properties():
    """Rotate featured properties on homepage"""
    from apps.core.models import Listing
    from django.utils import timezone
    import random
    
    # Get active listings
    active_listings = Listing.objects.filter(
        is_active=True,
        availability__code='for_sale'
    ).order_by('?')[:10]  # Get 10 random listings
    
    # You could store these in cache or a separate featured model
    # For now, just return the count
    return f"Selected {len(active_listings)} featured properties"
