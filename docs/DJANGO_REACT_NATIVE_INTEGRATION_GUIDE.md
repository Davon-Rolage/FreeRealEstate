# Django to React Native Integration Guide

## Overview
This guide outlines the steps to integrate your Django real estate backend with the React Native mobile application. The integration will be done in phases to ensure a smooth transition.

## Phase 1: Backend API Preparation

### 1.1 Install Django REST Framework (DRF)
```bash
pip install djangorestframework
pip install django-cors-headers
pip install djangorestframework-simplejwt
pip install django-filter
pip install Pillow  # For image handling
```

### 1.2 Update Django Settings
Add to `INSTALLED_APPS` in `settings.py`:
- `rest_framework`
- `corsheaders`
- `rest_framework.authtoken`

Configure CORS for mobile development:
```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:19006",  # Expo web
    "exp://192.168.86.1:19000",  # Expo Go
]

# For production
CORS_ALLOW_ALL_ORIGINS = False  # Set to specific domains
```

### 1.3 Create API Serializers
For each app, create `serializers.py`:

#### Accounts App
- `UserSerializer` - Basic user info
- `ProfileSerializer` - Extended profile data
- `RegistrationSerializer` - User registration
- `LoginSerializer` - Custom login with JWT

#### Agents App
- `AgentSerializer` - Agent profile info
- `AgentVerificationSerializer` - Verification status
- `AgentRatingSerializer` - Ratings and reviews

#### Listings App
- `PropertySerializer` - Property details
- `PropertyListSerializer` - Minimal list view
- `PropertyImageSerializer` - Image uploads
- `PropertyTypeSerializer` - Property categories

#### Favorites App
- `FavoriteSerializer` - Favorite properties
- `SavedSearchSerializer` - Saved search criteria

#### Messaging App
- `MessageSerializer` - Chat messages
- `ConversationSerializer` - Chat threads

#### Search App
- `SearchSerializer` - Search results
- `SearchFilterSerializer` - Filter options

#### Notifications App
- `NotificationSerializer` - Push notification data

### 1.4 Create API Views
Convert existing class-based views to API views:

#### Authentication Endpoints
- `/api/auth/login/` - JWT login
- `/api/auth/register/` - User registration
- `/api/auth/refresh/` - Token refresh
- `/api/auth/logout/` - Blacklist token

#### Profile Endpoints
- `/api/auth/profile/` - Get/update profile
- `/api/auth/change-password/` - Password update
- `/api/auth/upload-avatar/` - Profile photo

#### Property Endpoints
- `/api/properties/` - List properties (with filtering)
- `/api/properties/<id>/` - Property details
- `/api/properties/featured/` - Featured listings
- `/api/property-types/` - Property categories

#### Agent Endpoints
- `/api/agents/` - List agents
- `/api/agents/<id>/` - Agent profile
- `/api/agents/contact/` - Contact agent form

#### Favorites & Search
- `/api/favorites/` - Manage favorites
- `/api/search/` - Property search
- `/api/search/save/` - Save search criteria

#### Messaging
- `/api/messages/` - Get conversations
- `/api/messages/<id>/` - Chat messages
- `/api/messages/send/` - Send message

### 1.5 Implement JWT Authentication
```python
# settings.py
REST_framework = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

JWT_SETTINGS = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}
```

## Phase 2: React Native API Integration

### 2.1 Install Required Packages
```bash
npm install @react-native-async-storage/async-storage
npm install @react-native-netinfo/netinfo
npm install react-native-image-picker
npm install @react-native-community/netinfo
npm install react-native-keychain
```

### 2.2 Create API Service Structure
```
src/
  services/
    api.ts          # Base API configuration
    auth.ts         # Authentication service
    properties.ts   # Property API calls
    agents.ts       # Agent API calls
    messages.ts     # Messaging API
    favorites.ts    # Favorites API
  utils/
    storage.ts      # AsyncStorage helpers
    validation.ts   # Form validation
  hooks/
    useAuth.ts      # Authentication state
    useApi.ts       # Generic API hook
```

### 2.3 Authentication Flow
1. Store JWT tokens securely using React Native Keychain
2. Implement automatic token refresh
3. Handle offline authentication state
4. Create auth context provider

### 2.4 Image Handling
- Implement image picker for property photos
- Handle multipart form data uploads
- Create image caching strategy
- Implement lazy loading for property images

### 2.5 Real-time Features
For messaging and notifications:
- Option 1: WebSocket integration
- Option 2: Push notifications with polling fallback
- Option 3: Firebase Cloud Messaging

## Phase 3: Data Synchronization

### 3.1 Offline Support
- Implement Redux/MobX for state management
- Store critical data locally (SQLite/AsyncStorage)
- Sync strategy when online
- Conflict resolution

### 3.2 Caching Strategy
- Cache property listings
- Cache user profiles
- Implement cache invalidation
- Handle stale data

### 3.3 Pagination & Performance
- Implement infinite scroll for listings
- Use cursor-based pagination
- Optimize API calls with debouncing
- Implement request deduplication

## Phase 4: Security Considerations

### 4.1 API Security
- Implement rate limiting
- Add API versioning
- Secure file uploads
- Validate all inputs

### 4.2 Mobile Security
- Store tokens securely
- Implement certificate pinning
- Add biometric auth option
- Handle session expiration

## Phase 5: Location Services & Maps

### 5.1 Maps Integration
Install required packages:
```bash
npm install react-native-maps
npm install expo-location
npm install react-native-geolocation-service
```

### 5.2 Location-Based Features
- Property location display with map view
- "Near me" property search
- Calculate distances to amenities
- Map-based property browsing
- Location-based notifications

### 5.3 Django Location API
Add location serializers:
- `LocationSerializer` - GPS coordinates
- `NearbyPropertiesSerializer` - Proximity search
- `AreaSerializer` - Neighborhood info

## Phase 6: Internationalization (i18n)

### 6.1 Multi-language Support
Given Django has Thai, Russian, and Chinese locales:
- Install i18n packages: `npm install i18next react-i18next`
- Configure language detection
- Load translations from Django API
- Implement language switcher in mobile app

### 6.2 API Localization
- Add `Accept-Language` header to API requests
- Serve translated content from Django
- Handle RTL languages (if needed)
- Localize date formats and currencies

## Phase 7: Testing & Deployment

### 7.1 API Testing
- Write unit tests for serializers
- Test authentication flows
- Mock API responses for mobile testing
- Load testing for critical endpoints

### 7.2 Mobile Testing
- Test offline scenarios
- Test on various screen sizes
- Performance testing
- Battery usage optimization

### 7.3 Production Setup
- Configure production CORS
- Set up CDN for static files
- Implement monitoring
- Set up crash reporting

## Migration Priority Order

1. **High Priority** (Core Features)
   - Property browsing and search
   - User authentication
   - Property details view
   - Agent profiles

2. **Medium Priority** (Enhanced Features)
   - Favorites and saved searches
   - Messaging system
   - Property submission
   - Notifications

3. **Low Priority** (Advanced Features)
   - Real-time chat
   - Advanced filters
   - Analytics tracking
   - Social features

## Common Pitfalls & Solutions

### 1. CORS Issues
- Use ngrok for local development
- Configure allowed origins properly
- Handle preflight requests

### 2. Authentication State
- Persist auth across app restarts
- Handle token expiration gracefully
- Implement logout on all devices

### 3. Image Uploads
- Compress images before upload
- Handle upload progress
- Implement retry logic

### 4. Performance
- Implement lazy loading
- Use flat lists for large datasets
- Optimize re-renders

### 5. Offline Handling
- Show appropriate offline messages
- Queue actions when offline
- Sync data when back online

## Next Steps

1. Start with Phase 1 - setting up DRF and creating basic serializers
2. Implement authentication endpoints first
3. Create property listing endpoints
4. Set up the React Native API service layer
5. Integrate authentication in the mobile app
6. Implement property browsing functionality

Remember to test each phase thoroughly before moving to the next one.
