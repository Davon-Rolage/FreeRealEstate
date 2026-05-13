from django.utils.text import slugify
from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.contrib.sites.shortcuts import get_current_site
from django.urls import reverse
from django.core.cache import cache
import uuid
import decimal
import re
import hashlib
from datetime import datetime, timedelta
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError


def generate_unique_slug(model_class, title, instance=None):
    """Generate a unique slug for a model instance"""
    slug = slugify(title)
    unique_slug = slug
    
    # Add random suffix if slug already exists
    while model_class.objects.filter(slug=unique_slug).exists():
        if instance and model_class.objects.filter(slug=unique_slug, pk=instance.pk).exists():
            break
        unique_slug = f"{slug}-{uuid.uuid4().hex[:8]}"
    
    return unique_slug


def format_currency(amount, currency='USD'):
    """Format currency amount"""
    try:
        return f"${amount:,.2f}"
    except (ValueError, TypeError):
        return "$0.00"


def calculate_price_per_square_meter(price, square_meters):
    """Calculate price per square meter"""
    try:
        if square_meters and square_meters > 0:
            return price / square_meters
    except (ValueError, TypeError, ZeroDivisionError):
        pass
    return 0


def get_coordinates(address):
    """Get latitude and longitude for an address (with Redis caching)"""
    if not address or not address.strip():
        return {'latitude': None, 'longitude': None}
    
    # Build cache key from normalized address
    from utils.cache_utils import geocode_cache_key, CACHE_TTL_MONTH
    address_hash = hashlib.md5(address.strip().lower().encode()).hexdigest()
    cache_key = geocode_cache_key(address_hash)
    
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    
    try:
        geolocator = Nominatim(user_agent="realestate_platform")
        location = geolocator.geocode(address)
        
        if location:
            result = {
                'latitude': decimal.Decimal(str(location.latitude)),
                'longitude': decimal.Decimal(str(location.longitude))
            }
            cache.set(cache_key, result, CACHE_TTL_MONTH)
            return result
    except (GeocoderTimedOut, GeocoderServiceError, Exception):
        pass
    
    return {'latitude': None, 'longitude': None}


def send_email_notification(subject, message, recipient_list, template_name=None, context=None):
    """Send email notification"""
    try:
        if template_name and context:
            html_message = render_to_string(template_name, context)
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipient_list,
                html_message=html_message,
                fail_silently=False
            )
        else:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipient_list,
                fail_silently=False
            )
        return True
    except Exception as e:
        print(f"Email sending failed: {e}")
        return False


def get_client_ip(request):
    """Get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_agent(request):
    """Get user agent string"""
    return request.META.get('HTTP_USER_AGENT', '')


def truncate_words(text, num_words):
    """Truncate text to specified number of words"""
    words = text.split()
    if len(words) <= num_words:
        return text
    return ' '.join(words[:num_words]) + '...'


def get_listing_age(listing_date):
    """Get human-readable age of listing"""
    now = timezone.now()
    diff = now - listing_date
    
    days = diff.days
    if days == 0:
        hours = diff.seconds // 3600
        if hours == 0:
            return "Just now"
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif days == 1:
        return "Yesterday"
    elif days < 7:
        return f"{days} day{'s' if days != 1 else ''} ago"
    elif days < 30:
        weeks = days // 7
        return f"{weeks} week{'s' if weeks != 1 else ''} ago"
    elif days < 365:
        months = days // 30
        return f"{months} month{'s' if months != 1 else ''} ago"
    else:
        years = days // 365
        return f"{years} year{'s' if years != 1 else ''} ago"


def calculate_mortgage(principal, annual_rate, years):
    """Calculate monthly mortgage payment"""
    try:
        monthly_rate = annual_rate / 100 / 12
        num_payments = years * 12
        
        if monthly_rate == 0:
            return principal / num_payments
        
        monthly_payment = principal * (monthly_rate * (1 + monthly_rate) ** num_payments) / ((1 + monthly_rate) ** num_payments - 1)
        
        return round(monthly_payment, 2)
    except (ValueError, TypeError, ZeroDivisionError):
        return 0


def get_property_type_display(property_type):
    """Get display name for property type"""
    property_types = {
        'house': 'House',
        'apartment': 'Apartment',
        'condo': 'Condominium',
        'townhouse': 'Townhouse',
        'villa': 'Villa',
        'studio': 'Studio',
        'loft': 'Loft',
        'commercial': 'Commercial',
        'land': 'Land',
    }
    return property_types.get(property_type.lower(), property_type.title())


def extract_keywords_from_text(text, max_keywords=10):
    """Extract keywords from text"""
    # Simple keyword extraction - can be enhanced with NLP libraries
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    
    # Filter out common words
    stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 
                  'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 
                  'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'way', 'who', 
                  'boy', 'did', 'job', 'let', 'put', 'say', 'she', 'too', 'use'}
    
    keywords = [word for word in words if word not in stop_words]
    
    # Count frequency and return most common
    from collections import Counter
    word_counts = Counter(keywords)
    
    return [word for word, count in word_counts.most_common(max_keywords)]


def create_thumbnail(image_path, size=(300, 200)):
    """Create thumbnail for image"""
    try:
        from PIL import Image
        import os
        
        img = Image.open(image_path)
        img.thumbnail(size, Image.Resampling.LANCZOS)
        
        # Create thumbnail filename
        base, ext = os.path.splitext(image_path)
        thumbnail_path = f"{base}_thumb{ext}"
        
        img.save(thumbnail_path)
        return thumbnail_path
    except Exception as e:
        print(f"Thumbnail creation failed: {e}")
        return image_path


def watermark_image(image_path, text="Real Estate"):
    """Add watermark to image"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        import os
        
        img = Image.open(image_path)
        draw = ImageDraw.Draw(img)
        
        # Try to use a default font
        try:
            font = ImageFont.truetype("arial.ttf", 36)
        except:
            font = ImageFont.load_default()
        
        # Calculate text size and position
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = img.width - text_width - 10
        y = img.height - text_height - 10
        
        # Add semi-transparent watermark
        draw.text((x, y), text, font=font, fill=(255, 255, 255, 128))
        
        watermarked_path = image_path.replace('.', '_watermarked.')
        img.save(watermarked_path)
        
        return watermarked_path
    except Exception as e:
        print(f"Watermark creation failed: {e}")
        return image_path


def generate_sitemap_urls():
    """Generate URLs for sitemap"""
    from django.urls import reverse
    from apps.listings.models import Listing
    from apps.agents.models import AgentProfile
    
    urls = []
    
    # Static pages
    static_pages = [
        'listings:index',
        'listings:list',
        'agents:list',
        'search:search',
        'accounts:register',
    ]
    
    for page in static_pages:
        try:
            url = reverse(page)
            urls.append({
                'location': url,
                'changefreq': 'daily',
                'priority': 0.8
            })
        except:
            pass
    
    # Dynamic listings
    listings = Listing.objects.filter(is_public=True)
    for listing in listings:
        urls.append({
            'location': reverse('listings:detail', kwargs={'slug': listing.slug}),
            'changefreq': 'weekly',
            'priority': 0.6,
            'lastmod': listing.updated_at
        })
    
    # Agent profiles
    agents = AgentProfile.objects.filter(is_verified=True)
    for agent in agents:
        urls.append({
            'location': reverse('agents:detail', kwargs={'pk': agent.pk}),
            'changefreq': 'monthly',
            'priority': 0.5,
            'lastmod': agent.updated_at
        })
    
    return urls


def get_popular_searches(limit=10):
    """Get popular search terms"""
    from apps.search.models import SearchHistory
    from collections import Counter
    
    recent_searches = SearchHistory.objects.filter(
        created_at__gte=timezone.now() - timedelta(days=30)
    )
    
    search_terms = []
    for search in recent_searches:
        params = search.search_params
        if 'location' in params:
            search_terms.append(params['location'])
    
    term_counts = Counter(search_terms)
    return term_counts.most_common(limit)


def create_user_profile(sender, instance, created, **kwargs):
    """Create user profile when user is created"""
    if created:
        from apps.accounts.models import Profile
        Profile.objects.create(user=instance)


def get_listing_stats():
    """Get listing statistics"""
    from apps.listings.models import Listing
    from django.db.models import Count, Avg, Sum
    
    stats = {
        'total_listings': Listing.objects.count(),
        'public_listings': Listing.objects.filter(is_public=True).count(),
        'featured_listings': Listing.objects.filter(is_featured=True).count(),
        'avg_price': Listing.objects.aggregate(avg_price=Avg('sale_price'))['avg_price'] or 0,
        'total_value': Listing.objects.aggregate(total_value=Sum('sale_price'))['total_value'] or 0,
        'listings_by_type': Listing.objects.values('property_type__name').annotate(count=Count('id')),
        'recent_listings': Listing.objects.filter(is_public=True).order_by('-created_at')[:5],
    }
    
    return stats


