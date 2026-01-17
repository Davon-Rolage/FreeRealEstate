# Changelog

All notable changes to the platform `FreeRealEstate Property 99` will be documented on this page.

## [1.4.1] - 17/01/2026

### Fixed
- **Mobile Connectivity**: Fixed mobile app fetching data from the wrong URL by updating API configuration
- **Mobile Navbar**: Resolved buggy navbar behavior on mobile view and improved dropdown visibility
- **Privacy Logic**: Updated favorites visibility logic to show private listings only to owners

### Added
- **Mobile Build**: Included latest mobile application build (v1.0.0 apk)

### Improved
- **Performance**: Implemented cache-busting for static assets in base template

---

## [1.4.0] - 10/01/2026

### Added
- **Mobile App v1.0.0**: Released first version of React Native mobile app (.apk available)
  - Property browsing with filters and search
  - User authentication and profile management
  - Favorites and My Properties screens
  - Agent dashboard for verified agents
  - Dark/Light theme support with system preference detection
  - Pull-to-refresh functionality
  - Property detail pages with image galleries
- **Legal Documents**: Privacy Policy and Terms of Service
  - Full legal pages on web with responsive design
  - Legal screens in mobile app (accessible from Profile)
  - Links in website footer
- **Internationalization Improvements**:
  - Unified translation management script (`scripts/manage_translations.py`)
  - Completed Russian and Thai translations (removed all fuzzy entries)
  - Comprehensive i18n documentation (`docs/INTERNATIONALIZATION.md`)
- **Documentation**:
  - Legal documents importance guide (`docs/LEGAL_DOCUMENTS_IMPORTANCE.md`)
  - Internationalization guide with step-by-step instructions
- **Unit Tests**: Added more comprehensive test coverage across modules

### Improved
- Footer redesigned with legal links (Privacy Policy, Terms of Service)
- Social media icons updated (Meta, Instagram, Line, TikTok)
- Translation workflow simplified with single unified script
- Mobile app profile screen with legal section

### Fixed
- Authentication flow issues in mobile app
- Image optimization and testing improvements
- Various UI/UX improvements across web and mobile

---

## [1.3.3] - 20/12/2025

### Added
- Functionality for blocking other users
- Functionality for saving searches
- Sorting functionality for property features
- Email alerts for saved searches
- `django-imagekit` module for image optimization

### Improved
- Image optimization with celery maintenance command
- Update parallel test configuration to use spawn method
- Image preview load time optimization (using FileReader API instead of AJAX)
- Listing edit page styling and functionality (Action buttons are now fixed on mobile and floating on desktop)

### Fixed
- Failing tests run by 'python manage.py run_tests --parallel' command

## [1.3.2] - 17/12/2025

### Added
- Unittests for Agent Verification
- Agent profile creation and verification workflow
- Image upload error in production (slow upload with error but saves successfully)
- Minimum lease search field not working in search page
- Boolean fields not selectable when clicking on create listing page
- Mobile layout issues on listings and favorites pages
- Image optimization with celery maintenance command
- Minimum lease months field display on listing detail page

### Fixed
- Failing tests run by 'python manage.py run_tests --parallel' command
- Celery beat task for cleanup of expired tokens
- Daily database backup celery task

### Improved
- Property features section styling and functionality
- Mobile responsive design across multiple pages

---

## [1.3.1] - 16/12/2025

### Fixed
- Profile page bio and location fields becoming blank when editing
- Property features display and styling on edit listing page
- Compare page styling and layout issues
- Price alignment for properties with both sale and rent prices

### Added
- Minimum lease months field to property model, soon to be added to the filter sidebar
- Consistent styling for "min. X months" text across all property views
- User search button on `compose message` page for mobile experience
- Login attempt limit: 15 failed attempts blocks user for 24 hours
- Agent registration and profile creation workflow

### Improved
- Restyled index page, listing create/edit/detail page
- Enhanced security by using slugs instead of IDs in compare page URLs
---

## [1.3.0] - 15/12/2025

### Added
- Staff-only changelog feature accessible from navbar
- Floating filter sidebar is now wider
- Proper back button in messaging app for mobile navigation
- Image upload limit warning (max 10 images) on create/edit listing pages

### Fixed
- Mobile messaging text overflow issues
- Search results not stacking vertically on mobile
- Static files serving in development environment
- Password visibility toggle on login page

### Improved
- Removed agent model field `years_of_experience` from the database
- Removed sorting options from agent list (experience, specialties, top rated)
- Profile dropdown buttons now full width on mobile
- Docker configuration for local development
- Mobile messaging layout

---

## [1.2.0] - 13/12/2025

### Added
- Production deployment configuration
- WebSocket support with daphne server
- Comprehensive test suite

### Fixed
- Avatar display issues across the platform
- Image optimization for better performance

### Changed
- Replaced gunicorn with daphne for production WebSocket support

---

## [1.1.0] - 05/12/2025

### Added
- Real-time messaging system with WebSocket support
- Notification system for user interactions
- Property favorites feature
- Enhanced search functionality with filters

### Improved
- Search performance with optimized queries
- User dashboard with better analytics

---

## [1.0.0] - 01/12/2025

### Added
- Core property listing and management system
- User authentication and profiles
- Agent registration and verification
- Property search and filtering
- Multi-language support (English, Thai, Russian)
- Responsive design for mobile devices

### Features
- Property CRUD operations
- User dashboard
- Agent profiles
- Property image galleries

---

## Planned Features

### Quick Wins & Bug Fixes
- Add a relevant icon to the mobile app

### In Development
- Image upload optimization with Celery
- Revise user dashboard content
- Push notifications for mobile app

### Future Releases
- Advanced property analytics dashboard
- Virtual property tours
- Mortgage calculator
- Integrated payment system
- iOS App Store release
