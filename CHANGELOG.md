# Changelog

All notable changes to the platform `FreeRealEstate Property 99` will be documented on this page.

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
- On `listings` and `favorites` pages, fix the layout issue in mobile view
- Fix styling of property compare page
- Fix showing and adding `property_features` to listings

### In Development
- Image upload optimization with Celery
- Revise user dashboard content

### Future Releases
- Mobile app (React Native)
- Advanced property analytics dashboard
- Virtual property tours
- Mortgage calculator
- Integrated payment system
