# React Native for Django Developers

## Table of Contents
1. [Core Concepts & Mental Model](#core-concepts--mental-model)
2. [Similarities with Django](#similarities-with-django)
3. [Key Differences](#key-differences)
4. [Project Structure](#project-structure)
5. [Implementing Features: A Practical Example](#implementing-features-a-practical-example)
6. [State Management](#state-management)
7. [Navigation](#navigation)
8. [API Integration](#api-integration)
9. [Git Best Practices](#git-best-practices)
10. [Development Workflow](#development-workflow)
11. [Testing & Debugging](#testing--debugging)
12. [Common Pitfalls](#common-pitfalls)

## Core Concepts & Mental Model

### Django vs React Native Philosophy
- **Django**: Server-side, request-response cycle, renders HTML on server
- **React Native**: Client-side, component-based, renders native UI components on device

### Key Mental Shift
Instead of thinking in terms of HTTP requests and templates, think in terms of:
- **Components** (like Django template tags, but with logic and state)
- **State** (like Django context, but reactive and mutable)
- **Props** (like template context variables passed to components)
- **Events** (like form submissions, but immediate and client-side)

## Similarities with Django

### 1. Component-Based Architecture
```javascript
// React Native Component
function PropertyCard({ property }) {
  return <Text>{property.title}</Text>;
}

// Similar to Django Template with Context
<!-- property_card.html -->
<h1>{{ property.title }}</h1>
```

### 2. Modular Structure
- Django: Apps with models, views, templates
- React Native: Components, screens, services, utilities

### 3. Routing/URLs
```javascript
// React Native (Expo Router)
<Stack.Screen name="property/[id]" component={PropertyDetail} />

// Django URLs
path('property/<int:id>/', views.PropertyDetailView.as_view())
```

### 4. Data Fetching
Both need to handle async operations and loading states.

## Key Differences

### 1. Server vs Client
| Django | React Native |
|--------|--------------|
| Runs on server | Runs on device |
| Python | JavaScript/TypeScript |
| Templates render on server | Components render on device |
| Stateless HTTP requests | Persistent app state |

### 2. Language & Ecosystem
- **Django**: Python, mature batteries-included
- **React Native**: JavaScript/TypeScript, npm ecosystem, fast-paced

### 3. UI Development
| Django | React Native |
|--------|--------------|
| HTML/CSS templates | Native components via JSX |
| CSS for styling | StyleSheet objects or styled-components |
| Responsive via CSS | Responsive via flexbox and device dimensions |

### 4. Data Flow
```python
# Django: Request -> View -> Template -> Response
def property_list(request):
    properties = Property.objects.all()
    return render(request, 'list.html', {'properties': properties})
```

```javascript
// React Native: Component -> State -> UI -> Event -> State
function PropertyList() {
  const [properties, setProperties] = useState([]);
  
  useEffect(() => {
    fetchProperties().then(setProperties);
  }, []);
  
  return properties.map(p => <PropertyCard key={p.id} property={p} />);
}
```

## Project Structure

```
FreeRealEstateMobile/
├── app/                    # Main app screens (like Django templates)
│   ├── (tabs)/            # Tab navigation screens
│   │   └── index.tsx      # Home screen
│   ├── _layout.tsx        # Root layout (like base.html)
│   └── ...                # Other screens
├── components/            # Reusable components (like Django template tags)
├── config/               # Configuration files
│   └── api.ts           # API endpoints (like Django settings)
├── constants/            # App constants
├── hooks/               # Custom React hooks
├── services/            # API services (like Django API views)
├── utils/               # Utility functions
├── assets/              # Images, fonts, etc.
├── package.json         # Dependencies (like requirements.txt)
└── app.json            # Expo configuration
```

## Implementing Features: A Practical Example

### Example: Add User Count to Index Page

#### Step 1: Create API Service
```javascript
// services/userService.js
export const getUserCount = async () => {
  const response = await fetch(`${API_CONFIG.BASE_URL}/api/users/count/`);
  return response.json();
};
```

#### Step 2: Create Custom Hook (Optional but Recommended)
```javascript
// hooks/useUserCount.js
export const useUserCount = () => {
  const [count, setCount] = useState(null);
  const [loading, setLoading] = useState(true);
  
  useEffect(() => {
    getUserCount().then(data => {
      setCount(data.count);
      setLoading(false);
    });
  }, []);
  
  return { count, loading };
};
```

#### Step 3: Update Component
```javascript
// app/(tabs)/index.tsx
import { useUserCount } from '../../hooks/useUserCount';

export default function HomeScreen() {
  const { count: userCount, loading: usersLoading } = useUserCount();
  const { count: propertyCount, loading: propertiesLoading } = usePropertyCount();
  
  if (usersLoading || propertiesLoading) {
    return <ActivityIndicator />;
  }
  
  return (
    <View>
      <Text>Hello! We have {propertyCount} properties.</Text>
      <Text>And {userCount} users!</Text>
    </View>
  );
}
```

#### Files You Typically Edit for New Features:
1. **API Service** (`services/`) - Fetch data from Django
2. **Hook** (`hooks/`) - Reusable state logic
3. **Component** (`app/` or `components/`) - UI implementation
4. **Navigation** (`app/_layout.tsx`) - Add new routes
5. **Types** (`types/`) - TypeScript interfaces (if using TS)

## State Management

### 1. Local Component State
```javascript
const [count, setCount] = useState(0);
```

### 2. Global State (Context API)
```javascript
// contexts/AuthContext.js
const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  // ...
};

// Usage in component
const { user } = useContext(AuthContext);
```

### 3. State Management Libraries
- **Redux**: Like Django sessions but more complex
- **Zustand**: Simpler alternative to Redux
- **React Query/SWR**: For server state management

## Navigation

### Expo Router (File-based Routing)
```
app/
├── (tabs)/
│   ├── index.tsx      -> /
│   ├── profile.tsx    -> /profile
│   └── settings.tsx   -> /settings
├── property/
│   ├── [id].tsx       -> /property/123
│   └── edit/
│       └── [id].tsx   -> /property/edit/123
└── _layout.tsx        -> Layout configuration
```

### Navigation Patterns
- **Stack Navigation**: Like Django's class-based views with back button
- **Tab Navigation**: Like Django's navbar with multiple sections
- **Drawer Navigation**: Slide-out menu

## API Integration

### Best Practices
1. **Create a dedicated API config file**
2. **Use async/await for API calls**
3. **Handle loading and error states**
4. **Implement proper error handling**
5. **Use TypeScript for type safety**

### Example API Service
```javascript
// config/api.ts
export const API_CONFIG = {
  BASE_URL: 'http://192.168.1.36:15051',
  ENDPOINTS: {
    PROPERTIES: '/api/properties/',
    PROPERTY_COUNT: '/api/properties/count/',
    USERS: '/api/users/',
  }
};

// services/apiService.js
import { API_CONFIG } from '../config/api';

export const apiClient = {
  get: async (endpoint) => {
    const response = await fetch(`${API_CONFIG.BASE_URL}${endpoint}`);
    if (!response.ok) throw new Error('API request failed');
    return response.json();
  },
  // Add post, put, delete methods as needed
};
```

## Git Best Practices

### Repository Strategy
**Option 1: Monorepo (Recommended for related projects)**
```
my-real-estate-app/
├── backend/          # Django project
├── mobile/           # React Native project
├── web/              # Optional web frontend
└── .gitignore        # Single repository
```

**Option 2: Separate Repositories**
```
freerealestate-backend/     # Django repo
freerealestate-mobile/      # React Native repo
```

### Git Workflow
1. **Same commands as Django**: `git add`, `git commit`, `git push`
2. **Branch strategy**: Same as Django (feature branches, PRs)
3. **.gitignore considerations**:
   ```gitignore
   # React Native specific
../node_modulesles/
   .expo/
   dist/
   web-build/
   
   # Don't ignore
   package.json
   package-lock.json
   ```

### Deployment Considerations
- **Django**: Deploy to server, run migrations
- **React Native**: Build and submit to app stores
- **Version alignment**: API versioning is crucial when mobile apps are in production

## Development Workflow

### 1. Running the App
```bash
# Start Expo dev server
npx expo start

# Options:
# - Press 'a' for Android
# - Press 'i' for iOS
# - Scan QR code with Expo Go app
# - Press 'w' for web
```

### 2. Development Options

#### Option A: Expo Go (Fastest for development)
- Install Expo Go app on phone
- Scan QR code
- Instant updates
- Limited to Expo's capabilities

#### Option B: Development Build (Full native capabilities)
- Build once with `npx expo run:android`
- Connect device via USB or use emulator
- Full native modules support
- Slower build times

#### Option C: Android Emulator/iOS Simulator
- No physical device needed
- Full debugging capabilities
- Can be slower than real device

### 3. Debugging Tools
- **Flipper**: Advanced debugging tool
- **React Native Debugger**: Redux debugger, network inspector
- **Console logs**: `console.log()` works like Django's `print()`
- **React DevTools**: Component inspector

## Testing & Debugging

### Testing
```javascript
// Component testing with Jest
import { render, screen } from '@testing-library/react-native';
import HomeScreen from '../app/(tabs)/index';

test('shows property count', async () => {
  render(<HomeScreen />);
  expect(await screen.findByText('Hello! We have 11 properties')).toBeTruthy();
});
```

### Debugging Tips
1. **Use console.log liberally** (like Django's print())
2. **React DevTools** for component inspection
3. **Network tab** in Flipper for API debugging
4. **Remote debugging** in Chrome for web-like debugging

## Common Pitfalls

### 1. Async State Updates
```javascript
// WRONG
const [count, setCount] = useState(0);
setCount(count + 1);
console.log(count); // Still 0!

// CORRECT
setCount(prev => prev + 1);
// Or use useEffect to detect changes
```

### 2. Dependency Array in useEffect
```javascript
// Infinite loop!
useEffect(() => {
  fetchData();
}, [someObject]); // Object reference changes every render

// Correct
useEffect(() => {
  fetchData();
}, [someObject.id]); // Use primitive values
```

### 3. Stale Closures
```javascript
// Problem: Captures old state value
useEffect(() => {
  const timer = setInterval(() => {
    console.log(count); // Always shows initial value
  }, 1000);
}, []);

// Solution: Use functional updates
setCount(currentCount => currentCount + 1);
```

## Next Steps to Proficiency

### 1. Master the Fundamentals
- React hooks (useState, useEffect, useContext)
- Flexbox layout
- Navigation patterns
- API integration

### 2. Learn Advanced Concepts
- State management (Redux/Zustand)
- Performance optimization
- Native modules
- Push notifications

### 3. Best Practices
- TypeScript for type safety
- Proper error boundaries
- Code organization
- Testing strategies

### 4. Build Real Projects
- Start with simple CRUD apps
- Implement authentication
- Add real-time features
- Publish to app stores

## Resources

### Documentation
- [React Native Docs](https://reactnative.dev/)
- [Expo Documentation](https://docs.expo.dev/)
- [React Navigation](https://reactnavigation.org/)

### Learning Platforms
- React Native Training courses
- YouTube tutorials
- Official examples

### Community
- React Native Discord
- Stack Overflow
- GitHub discussions

---

Remember: React Native has a steeper learning curve coming from Django, but your understanding of backend concepts, API design, and project organization will be invaluable. Focus on the reactive programming model and component-based thinking, and you'll be building amazing mobile apps in no time!
