# Django Real Estate Platform - Complete Recreation & Enhancement Prompt

Create a comprehensive Django real estate platform with the following specifications, following DRY principles and modern web development practices.

## Project Overview
Build a feature-rich real estate listing platform where users can register, create property listings, upload images, search for properties, and agents can manage their profiles and listings. The platform should include user authentication, agent verification system, and advanced property search capabilities.

## Technical Stack
- **Backend**: Django 5.2+ with Python 3.11+
- **Frontend**: Bootstrap 5.3.8 (use exact version specified)
- **Database**: SQLite for development, PostgreSQL ready for production
- **Additional**: Django-Humanize, Django-Extensions, Pillow for image handling
- **Architecture**: Follow Django best practices with proper app separation

## Project Structure

```
real_estate_platform/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── config/                     # Main project config (renamed from project_name)
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── development.py
│   │   ├── production.py
│   │   └── testing.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── static/
│   ├── css/
│   │   ├── main.css
│   │   ├── components/
│   │   │   ├── navbar.css
│   │   │   ├── footer.css
│   │   │   ├── forms.css
│   │   │   └── cards.css
│   │   └── pages/
│   │       ├── home.css
│   │       └── listings.css
│   ├── js/
│   │   ├── main.js
│   │   ├── components/
│   │   │   ├── image-uploader.js
│   │   │   ├── form-handler.js
│   │   │   ├── search-filters.js
│   │   │   └── map-integration.js
│   │   └── pages/
│   │       ├── listing-create.js
│   │       └── dashboard.js
│   ├── images/
│   │   ├── placeholders/
│   │   └── icons/
│   └── vendor/                 # Third-party CSS/JS if needed
├── media/
│   ├── listing_images/
│   ├── agency_logos/
│   ├── agent_profiles/
│   └── documents/
├── templates/
│   ├── base.html
│   ├── includes/
│   │   ├── navbar.html
│   │   ├── footer.html
│   │   ├── messages.html
│   │   └── pagination.html
│   └── errors/
│       ├── 404.html
│       ├── 500.html
│       └── 403.html
├── apps/
│   ├── accounts/              # User management
│   ├── listings/              # Property listings
│   ├── agents/                # Agent management
│   ├── core/                  # Shared models and utilities
│   ├── search/                # Advanced search functionality
│   ├── favorites/             # User favorites system
│   ├── reviews/               # Property and agent reviews
│   ├── messaging/             # Internal messaging system
│   └── notifications/         # Notification system
└── utils/
    ├── __init__.py
    ├── mixins.py
    ├── validators.py
    ├── helpers.py
    └── decorators.py
```

## Core Apps & Models

### 1. Accounts App (`apps/accounts`)
**Purpose**: User authentication and profile management

**Models**:
```python
class User(AbstractUser):
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True)
    is_agent = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    date_of_birth = models.DateField(null=True, blank=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True)
    bio = models.TextField(max_length=500, blank=True)
    location = models.CharField(max_length=100, blank=True)
    website = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    preferred_language = models.CharField(max_length=10, default='en')
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)
    saved_searches = models.JSONField(default=list)
```

**Key Features**:
- Email-based authentication with username optional
- Custom user registration/login forms
- Profile editing with avatar upload
- Password reset functionality
- Dashboard with user statistics
- Activity logging
- Social login integration (OAuth2 for Google, Facebook)

### 2. Core App (`apps/core`)
**Purpose**: Shared models and core functionality

**Models**:
```python
class PropertyType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    icon = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    
class Availability(models.Model):
    name = models.CharField(max_length=50, unique=True)
    color = models.CharField(max_length=7, default='#007bff')  # Hex color
    
class Listing(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    rental_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    property_type = models.ForeignKey(PropertyType, on_delete=models.SET_NULL, null=True)
    bedrooms = models.PositiveIntegerField(null=True, blank=True)
    bathrooms = models.PositiveIntegerField(null=True, blank=True)
    square_meters = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default='USA')
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    availabilities = models.ManyToManyField(Availability, blank=True)
    is_public = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    year_built = models.PositiveIntegerField(null=True, blank=True)
    parking_spaces = models.PositiveIntegerField(default=0)
    furnished = models.BooleanField(default=False)
    pet_friendly = models.BooleanField(default=False)
    listed_date = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)
    view_count = models.PositiveIntegerField(default=0)
    contact_count = models.PositiveIntegerField(default=0)
    profile_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='listings')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
class Image(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='images')
    image_file = models.ImageField(upload_to='listing_images/')
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
class PropertyFeature(models.Model):
    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, blank=True)
    listings = models.ManyToManyField(Listing, blank=True)
```

### 3. Agents App (`apps/agents`)
**Purpose**: Real estate agent management and verification

**Models**:
```python
class Agency(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    address = models.TextField()
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    website = models.URLField(blank=True)
    logo = models.ImageField(upload_to='agency_logos/', blank=True)
    license_number = models.CharField(max_length=50, blank=True)
    established_year = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
class AgentProfile(models.Model):
    profile_user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='agent_profile')
    agency = models.ForeignKey(Agency, on_delete=models.SET_NULL, null=True, blank=True)
    license_number = models.CharField(max_length=50, blank=True)
    bio = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    profile_picture = models.ImageField(upload_to='agent_profiles/', blank=True)
    is_verified = models.BooleanField(default=False)
    verification_documents = models.JSONField(default=list)
    years_of_experience = models.PositiveIntegerField(default=0)
    specialties = models.CharField(max_length=255, blank=True)
    languages = models.CharField(max_length=255, blank=True)
    service_areas = models.JSONField(default=list)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    total_sales = models.PositiveIntegerField(default=0)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    social_links = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
```

### 4. Search App (`apps/search`)
**Purpose**: Advanced search functionality with filters

**Models**:
```python
class SavedSearch(models.Model):
    profile_user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    search_params = models.JSONField()
    email_alerts = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
class SearchHistory(models.Model):
    profile_user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    search_params = models.JSONField()
    ip_address = models.GenericIPAddressField()
    created_at = models.DateTimeField(auto_now_add=True)
```

### 5. Favorites App (`apps/favorites`)
**Purpose**: User favorites and saved listings

**Models**:
```python
class Favorite(models.Model):
    profile_user = models.ForeignKey(User, on_delete=models.CASCADE)
    listing = models.ForeignKey('core.Listing', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['profile_user', 'listing']
```

### 6. Reviews App (`apps/reviews`)
**Purpose**: Review system for properties and agents

**Models**:
```python
class PropertyReview(models.Model):
    listing = models.ForeignKey('core.Listing', on_delete=models.CASCADE, related_name='reviews')
    profile_user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(choices=[(i, i) for i in range(1, 6)])
    title = models.CharField(max_length=100)
    comment = models.TextField()
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
class AgentReview(models.Model):
    agent = models.ForeignKey(AgentProfile, on_delete=models.CASCADE, related_name='reviews')
    profile_user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField()
    transaction_type = models.CharField(max_length=20, choices=[('buy', 'Buy'), ('sell', 'Sell'), ('rent', 'Rent')])
    created_at = models.DateTimeField(auto_now_add=True)
```

## Key Features to Implement

### 1. Advanced Property Search
- Full-text search across title, description, address
- Filter by property type, price range, bedrooms, bathrooms
- Location-based search with radius
- Map integration (Leaflet or Google Maps)
- Save search functionality
- Search history
- Auto-suggestions

### 2. Image Management System
- Drag-and-drop image upload (Dropzone.js style)
- Multiple image support
- Image optimization and thumbnails
- Primary image selection
- Image ordering
- Watermarking capability
- Bulk image operations

### 3. User Dashboard
- Personal statistics
- Listing management
- Saved favorites
- Message center
- Search alerts
- Profile settings
- Activity timeline

### 4. Agent Features
- Agent registration and verification
- Agency management
- Performance analytics
- Lead generation tools
- Client management
- Commission tracking

### 5. Enhanced Functionality
- **Property Comparison**: Compare multiple properties side-by-side
- **Mortgage Calculator**: Integrated calculator on property pages
- **Virtual Tours**: Support for 360° images/video tours
- **Neighborhood Information**: Schools, transport, amenities
- **Market Analytics**: Price trends, market reports
- **Document Management**: Upload contracts, disclosures
- **Appointment Scheduling**: Book property viewings
- **Mobile Responsive**: PWA-ready design
- **Multi-language Support**: i18n implementation
- **SEO Optimization**: Meta tags, sitemaps, structured data
- **Email Templates**: Beautiful transactional emails
- **Notification System**: Real-time updates
- **API Integration**: MLS, Zillow, Google Maps
- **Reporting System**: Analytics for admin/agents

## Frontend Requirements

### Bootstrap 5.3.8 Implementation
- Use exact Bootstrap 5.3.8 CDN or local files
- Custom SCSS variables for theming
- Bootstrap Icons for icons
- Responsive grid system
- Components: Cards, Modals, Forms, Navigation

### CSS Organization
```
static/css/
├── main.scss                 # Main stylesheet with imports
├── _variables.scss           # SCSS variables
├── _mixins.scss              # SCSS mixins
├── components/
│   ├── _navbar.scss
│   ├── _footer.scss
│   ├── _cards.scss
│   ├── _forms.scss
│   ├── _buttons.scss
│   └── _modals.scss
└── pages/
    ├── _home.scss
    ├── _listings.scss
    ├── _dashboard.scss
    └── _profile.scss
```

### JavaScript Organization
- Modular ES6+ JavaScript
- Separate files for different functionalities
- AJAX form handling
- Image upload with progress bars
- Interactive maps
- Real-time notifications
- Form validation

## Views Implementation

### Class-Based Views Structure
```python
# Listings App Views
class IndexView(TemplateView):
    # Homepage with featured listings and statistics
    
class ListingsView(ListView):
    # Paginated listing view with advanced filtering
    
class ListingDetailView(DetailView):
    # Property details with image gallery, reviews, contact form
    
class ListingCreateView(LoginRequiredMixin, CreateView):
    # Multi-step form with image upload
    
class ListingUpdateView(LoginRequiredMixin, UpdateView):
    # Edit existing listings with image management
    
class ListingDeleteView(LoginRequiredMixin, DeleteView):
    # Soft delete with confirmation

# Search App Views
class SearchView(ListView):
    # Advanced search with filters and map
    
class SavedSearchView(LoginRequiredMixin, ListView):
    # User's saved searches
```

## Forms Implementation

### Custom Forms with Validation
```python
class ListingForm(forms.ModelForm):
    # Multi-step form with JavaScript validation
    # Price validation
    # Image upload handling
    # Location validation
    
class ContactAgentForm(forms.Form):
    # Anti-spam protection
    # Email validation
    # Message templates
    
class ReviewForm(forms.ModelForm):
    # Rating system
    # Comment validation
    # Anti-duplicate submission
```

## Template Structure

### Base Template System
```html
<!-- base.html -->
{% load static %}
{% load i18n %}

<!DOCTYPE html>
<html lang="{% get_current_language as LANGUAGE_CODE %}{{ LANGUAGE_CODE }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Real Estate Platform{% endblock %}</title>
    
    <!-- Bootstrap 5.3.8 CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css" rel="stylesheet">
    
    <!-- Custom CSS -->
    <link href="{% static 'css/main.css' %}" rel="stylesheet">
    
    {% block extra_css %}{% endblock %}
</head>
<body>
    {% include 'includes/navbar.html' %}
    
    <main class="main-content">
        {% if messages %}
            {% include 'includes/messages.html' %}
        {% endif %}
        
        {% block content %}{% endblock %}
    </main>
    
    {% include 'includes/footer.html' %}
    
    <!-- Bootstrap 5.3.8 JS -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/js/bootstrap.bundle.min.js"></script>
    
    <!-- Custom JS -->
    <script src="{% static 'js/main.js' %}"></script>
    
    {% block extra_js %}{% endblock %}
</body>
</html>
```

## Settings Configuration

### Environment-Based Settings
```python
# settings/base.py
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Security
SECRET_KEY = os.environ.get('SECRET_KEY')
DEBUG = False
ALLOWED_HOSTS = []

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Authentication Backends
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'accounts.backends.EmailBackend',
]

# Installed Apps
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sitemaps',
    'django.contrib.gis',
    
    # Third-party
    'rest_framework',
    'corsheaders',
    'crispy_forms',
    'crispy_bootstrap5',
    
    # Local Apps
    'apps.accounts',
    'apps.listings',
    'apps.agents',
    'apps.core',
    'apps.search',
    'apps.favorites',
    'apps.reviews',
    'apps.messaging',
    'apps.notifications',
]

# Media Files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Static Files
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Email Configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST')
EMAIL_PORT = os.environ.get('EMAIL_PORT', 587)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True
LANGUAGES = [
    ('en', 'English'),
    ('es', 'Spanish'),
    ('fr', 'French'),
    ('de', 'German'),
]
```

## URL Configuration

### Comprehensive URL Structure
```python
# config/urls.py
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.listings.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('agents/', include('apps.agents.urls')),
    path('search/', include('apps.search.urls')),
    path('favorites/', include('apps.favorites.urls')),
    path('reviews/', include('apps.reviews.urls')),
    path('messages/', include('apps.messaging.urls')),
    path('notifications/', include('apps.notifications.urls')),
    path('api/', include('api.urls')),
    path('i18n/', include('django.conf.urls.i18n')),
]

# Static and media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
```

## Testing Requirements

### Comprehensive Test Suite
```python
# tests/test_models.py
class TestListingModel(TestCase):
    def test_listing_creation(self):
        # Test listing creation with all fields
        
    def test_slug_generation(self):
        # Test unique slug generation
        
    def test_price_validation(self):
        # Test price field validation

# tests/test_views.py
class TestListingViews(TestCase):
    def test_listings_view_status_code(self):
        # Test view responses
        
    def test_listing_create_view(self):
        # Test listing creation
        
    def test_permission_required_views(self):
        # Test authentication requirements

# tests/test_forms.py
class TestListingForms(TestCase):
    def test_listing_form_valid_data(self):
        # Test form validation
        
    def test_listing_form_invalid_data(self):
        # Test form errors
```

## Deployment Considerations

### Production Requirements
- Environment variables configuration
- Database migrations
- Static files collection
- Media file storage (AWS S3)
- Email service integration
- Logging configuration
- Security headers
- Performance optimization
- Caching strategy
- CDN integration

## Additional Enhancements

### 1. REST API
- Django REST Framework implementation
- API endpoints for mobile apps
- Authentication with JWT tokens
- API documentation with Swagger

### 2. Real-time Features
- WebSocket integration for messaging
- Live notifications
- Real-time property updates

### 3. Advanced Analytics
- Google Analytics integration
- Custom tracking events
- User behavior analysis
- Performance metrics

### 4. SEO & Marketing
- Meta tag optimization
- XML sitemaps
- Schema.org markup
- Social media integration
- Email marketing templates

### 5. Security Features
- Two-factor authentication
- CSRF protection
- XSS prevention
- SQL injection protection
- Rate limiting
- Content Security Policy

## Implementation Guidelines

### DRY Principles
1. **Reusable Components**: Create template partials for common elements
2. **Mixin Classes**: Use mixins for common view functionality
3. **Custom Template Tags**: For repeated template logic
4. **Utility Functions**: Centralize common operations
5. **Base Models**: Abstract base classes for common fields

### Code Quality Standards
1. **PEP 8 Compliance**: Consistent code formatting
2. **Type Hints**: Use Python type hints
3. **Docstrings**: Comprehensive documentation
4. **Logging**: Proper error logging
5. **Error Handling**: Graceful error management

### Performance Optimization
1. **Database Optimization**: Proper indexing, query optimization
2. **Caching Strategy**: Redis for caching
3. **Image Optimization**: WebP format, lazy loading
4. **Code Splitting**: Separate CSS/JS files
5. **Minification**: Compress static files

This comprehensive prompt provides a complete roadmap for creating a professional, feature-rich Django real estate platform with modern best practices, Bootstrap 5.3.8, and extensive functionality beyond the original project scope.
