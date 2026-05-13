# Portfolio Notice

This repository is a **sanitized clone** of a production real estate platform, created for portfolio and demonstration purposes.

## What Was Changed

- **Branding**: All references to the original project name have been replaced with `FreeRealEstate`.
- **Secrets**: All API keys, OAuth credentials, database passwords, and email credentials have been replaced with dummy placeholders.
- **Contact Information**: All real email addresses and domains have been replaced with `example.com` addresses.
- **Property Data**: All real property listing images have been removed. The `media/listing_images/` directory is empty and can be populated with demo data via the Django admin interface.
- **Environment**: `.env` files contain only localhost/development-safe values.

## What Was Preserved

- Full source code and architecture
- Feature set and functionality
- Documentation and coding guidelines
- Test suites

## Running Locally

1. Copy `.env.example` to `.env` and adjust if needed
2. Install dependencies: `pip install -r requirements.txt`
3. Run migrations: `python manage.py migrate`
4. Create a superuser: `python manage.py createsuperuser`
5. Start the server: `python manage.py runserver`

All data you create locally is demo data only.
