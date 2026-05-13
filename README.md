# FreeRealEstate — Portfolio Demo

> **Portfolio Notice**: This is a sanitized demonstration version of a production real estate platform. All proprietary branding, real customer data, and production secrets have been removed or anonymized. Property images are placeholders. This repository is intended for portfolio and educational purposes only.

A comprehensive Django-based real estate listing platform with advanced features for property management, agent verification, and user interactions.

## Features

### Core Functionality
- **User Authentication**: Email-based registration/login with social login options
- **Property Listings**: Create, edit, and manage property listings with images
- **Advanced Search**: Filter by location, price, property type, amenities
- **Agent Management**: Agent profiles, verification system, and agency management
- **User Dashboard**: Personal statistics, saved properties, and activity tracking
- **Messaging System**: Internal messaging between users and agents
- **Reviews & Ratings**: Property and agent review system
- **Favorites**: Save and manage favorite properties

### Advanced Features
- **Multi-step Forms**: Intuitive property listing creation process
- **Image Management**: Drag-and-drop upload with image optimization
- **Map Integration**: Location-based search with interactive maps
- **Email Notifications**: Automated email alerts and notifications
- **SEO Optimization**: Meta tags, sitemaps, and structured data
- **Mobile Responsive**: PWA-ready design with Bootstrap 5.3.8
- **Multi-language Support**: Internationalization (i18n) ready
- **REST API**: Django REST Framework for mobile app integration

## Tech Stack

- **Backend**: Django 5.2+ with Python 3.11+
- **Frontend**: Bootstrap 5.3.8, JavaScript ES6+
- **Database**: SQLite (development), PostgreSQL (production)
- **Additional**: Django-Humanize, Django-Extensions, Pillow, Django REST Framework

## Project Structure

```
FreeRealEstate/
├── manage.py
├── requirements.txt
├── .env.example
├── .env
├── .gitignore
├── README.md
├── FreeRealEstate/               # Main project config
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/                        # Django apps
│   ├── accounts/               # User management
│   ├── core/                   # Shared models and utilities
│   ├── listings/               # Property listings
│   ├── agents/                 # Agent management
│   ├── search/                 # Advanced search
│   ├── favorites/              # User favorites
│   ├── reviews/                # Review system
│   ├── messaging/              # Internal messaging
│   └── notifications/          # Notification system
├── tests/                      # Test files and utilities
│   ├── __init__.py
│   └── translations/           # Translation testing utilities
│       ├── __init__.py
│       ├── compile_translations.py
│       ├── test_dashboard_translations.py
│       ├── test_form_translations.py
│       └── test_translations.py
├── static/                     # Static files
│   ├── css/
│   ├── js/
│   └── images/
├── media/                      # User uploads
├── templates/                  # HTML templates
├── locale/                     # Translation files
│   ├── en/
│   ├── ru/
│   ├── th/
│   └── zh_Hans/
└── utils/                      # Utility functions
```

## Installation

### Prerequisites
- Python 3.11+
- pip and virtualenv
- Git

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd FreeRealEstate
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Mac/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment setup**
   The `.env` file contains sensitive configuration data and is automatically ignored by Git. Make sure to:
   - Set a strong `SECRET_KEY` for production
   - Configure email settings for notifications
   - Set up database credentials for production
   - Add any API keys (Google Maps, reCAPTCHA, etc.)

5. **Database migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Collect static files**
   ```bash
   python manage.py collectstatic
   ```

8. **Run development server**
   ```bash
   python manage.py runserver
   ```

Visit `http://127.0.0.1:8000` to access the application.

## Configuration

### Environment Variables

Key environment variables in `.env`:

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Email Configuration
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Database (for production)
DATABASE_URL=postgresql://username:password@localhost:5432/realestate_db
```

### Email Setup

For email functionality, configure SMTP settings in your `.env` file. For Gmail, you'll need to:
1. Enable 2-factor authentication
2. Generate an app password
3. Use the app password in `EMAIL_HOST_PASSWORD`

## Usage

### For Users
1. **Register**: Create an account with email verification
2. **Browse Properties**: Search and filter properties
3. **Save Favorites**: Add properties to your favorites list
4. **Contact Agents**: Send messages to property agents
5. **Write Reviews**: Rate and review properties and agents

### For Agents
1. **Register as Agent**: Create an agent profile with verification
2. **List Properties**: Add and manage your property listings
3. **Manage Inquiries**: Respond to user messages
4. **Track Performance**: View analytics and sales data

### For Administrators
1. **User Management**: Manage users and agent verification
2. **Content Moderation**: Review and moderate listings and reviews
3. **Analytics**: View platform statistics and reports
4. **System Configuration**: Manage platform settings

## API Endpoints

The platform includes REST API endpoints for mobile app integration:

- `/api/auth/` - Authentication endpoints
- `/api/listings/` - Property listings CRUD
- `/api/agents/` - Agent profiles
- `/api/search/` - Advanced search
- `/api/messages/` - Messaging system

## Testing

### Django Test Suite
Run the built-in Django test suite:

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test apps.listings
python manage.py test apps.accounts

# Run with coverage
coverage run --source='.' manage.py test
coverage report
```

### Translation Testing
The project includes utilities for testing internationalization:

```bash
# Test general translations
python tests/translations/test_translations.py

# Test dashboard-specific translations
python tests/translations/test_dashboard_translations.py

# Test form field translations
python tests/translations/test_form_translations.py

# Compile translation files
python tests/translations/compile_translations.py
```

### Running Tests
All test utilities are located in the `tests/` directory, with translation-specific tests in the `tests/translations/` subdirectory. Make sure your environment is properly configured before running translation tests.

## Deployment

### Production Setup

1. **Database Setup**: Configure PostgreSQL database
2. **Static Files**: Set up AWS S3 or similar for media storage
3. **Environment Variables**: Set production environment variables
4. **Security**: Configure SSL, security headers, and firewall
5. **Performance**: Set up Redis for caching and Celery for background tasks

### Docker Deployment

```bash
# Build and run with Docker
docker-compose up --build
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Code Style

- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings for functions and classes
- Write tests for new features
- Keep commits small and focused

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the GitHub repository
- Email: support@realestate-platform.com
- Documentation: [Link to documentation]

## Changelog

### Version 1.0.0
- Initial release with core functionality
- User authentication and profiles
- Property listing management
- Advanced search and filtering
- Agent verification system
- Messaging and notifications
- Review and rating system
- REST API endpoints
- Mobile-responsive design

## Roadmap

### Upcoming Features
- Virtual tour integration
- Mortgage calculator
- Market analytics dashboard
- Mobile apps (iOS/Android)
- Advanced reporting system
- Integration with MLS systems
- AI-powered property recommendations
- Blockchain for smart contracts

## Future Ideas & Plans

For detailed project plans and brainstorming, see: **[ROADMAP.md](./ROADMAP.md)**

## Security

- CSRF protection enabled
- XSS prevention measures
- SQL injection protection
- Secure password hashing
- Rate limiting on API endpoints
- SSL/TLS encryption in production

## Performance

- Database query optimization
- Caching with Redis
- Image optimization and CDN
- Lazy loading for images
- Minified CSS/JS files
- Database indexing

---

Built with ❤️ using Django and Bootstrap 5.3.8
