# React Native Mobile App Setup Guide for Django Project

## Overview
This guide will help you create a React Native mobile app that displays listings from your existing Django backend. We'll set up everything so you can work on both projects simultaneously in PyCharm.

## Prerequisites
- Windows 10/11
- Node.js (LTS version)
- Python 3.8+ (already installed for Django)
- PyCharm Professional or Community Edition
- Android Studio (for Android development)
- Physical Android device or Android emulator

---

## Step 1: Install Required Software

### 1.1 Install Node.js
1. Download Node.js LTS from https://nodejs.org/
2. Run the installer and follow the setup wizard
3. Verify installation:
   ```bash
   node --version
   npm --version
   ```

### 1.2 Install Chocolatey (Package Manager for Windows)
Open PowerShell as Administrator and run:
```powershell
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
```

### 1.3 Install Java Development Kit (JDK)
```powershell
choco install -y openjdk --version=17
```

### 1.4 Install Android Studio
1. Download from https://developer.android.com/studio
2. Install with default settings
3. Launch Android Studio and complete initial setup
4. Install Android SDK Platform 33 (or latest)
5. Configure Android Virtual Device (AVD):
   - Open AVD Manager in Android Studio
   - Create a virtual device (e.g., Pixel 6 with API 33)
   - Download and select the system image
   - Finish creation

### 1.5 Set Environment Variables
Add these to your Windows Environment Variables:
```
ANDROID_HOME=C:\Users\YourUsername\AppData\Local\Android\Sdk
JAVA_HOME=C:\Program Files\OpenJDK\openjdk-17
```
Add to PATH:
```
%ANDROID_HOME%\platform-tools
%ANDROID_HOME%\tools
%JAVA_HOME%\bin
```

---

## Step 2: Create React Native Project

### 2.1 Create the Project Structure
Open PowerShell in your project directory (same level as your Django project):
```powershell
npx react-native@latest init FreeRealEstateMobile
```

### 2.2 Navigate to Project
```powershell
cd FreeRealEstateMobile
```

### 2.3 Install Essential Libraries
```powershell
# Navigation
npm install @react-navigation/native @react-navigation/stack
npm install react-native-screens react-native-safe-area-context

# HTTP requests
npm install axios

# UI components (optional but recommended)
npm install react-native-elements
npm install react-native-vector-icons

# For handling images
npm install react-native-fast-image
```

---

## Step 3: Configure PyCharm for Dual Development

### 3.1 Open Both Projects in PyCharm
1. Open your Django project in PyCharm
2. Go to File → Settings → Project → Project Structure
3. Click "Add Content Root" and select your React Native project folder
4. Mark the React Native folder as a separate module

### 3.2 Configure Terminal in PyCharm
1. Go to File → Settings → Tools → Terminal
2. Set Shell path to: `powershell.exe`
3. This allows you to run both Django and React Native commands

### 3.3 Create Run Configurations
1. Django Server (already configured)
2. React Native Metro Bundler:
   - Click + → Add Configuration → Shell Script
   - Name: "React Native Metro"
   - Script path: `npm`
   - Script arguments: `start`
   - Working directory: path to your React Native project

3. React Native Android:
   - Click + → Add Configuration → Shell Script
   - Name: "React Native Android"
   - Script path: `npm`
   - Script arguments: `run android`
   - Working directory: path to your React Native project

---

## Step 4: Django Backend Preparation

### 4.1 Enable CORS
Install Django CORS headers:
```bash
pip install django-cors-headers
```

Add to your Django settings.py:
```python
INSTALLED_APPS = [
    ...
    'corsheaders',
    ...
]

MIDDLEWARE = [
    ...
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    ...
]

# Allow your mobile app
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

# Or allow all origins for development (not recommended for production)
CORS_ALLOW_ALL_ORIGINS = True
```

### 4.2 Create API Endpoint
Ensure your listings have a REST API endpoint. If you don't have one, install Django REST Framework:
```bash
pip install djangorestframework
```

Add to settings.py:
```python
INSTALLED_APPS = [
    ...
    'rest_framework',
    ...
]
```

Create a simple API view in your listings app:
```python
# apps/listings/views.py
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Listing
from .serializers import ListingSerializer

@api_view(['GET'])
def listings_api(request):
    listings = Listing.objects.filter(is_published=True)
    serializer = ListingSerializer(listings, many=True)
    return Response(serializer.data)
```

Add URL pattern in urls.py:
```python
# apps/listings/urls.py
from django.urls import path
from . import views

urlpatterns = [
    ...
    path('api/listings/', views.listings_api, name='listings_api'),
    ...
]
```

---

## Step 5: React Native App Development

### 5.1 Project Structure
In your React Native project, create this structure:
```
FreeRealEstateMobile/
├── src/
│   ├── components/
│   ├── screens/
│   ├── services/
│   └── utils/
├── App.js
└── package.json
```

### 5.2 Create API Service
Create `src/services/api.js`:
```javascript
import axios from 'axios';

const API_BASE_URL = 'http://YOUR_COMPUTER_IP:8000'; // Use your computer's IP, not localhost

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

export const getListings = async () => {
  try {
    const response = await api.get('/api/listings/');
    return response.data;
  } catch (error) {
    console.error('Error fetching listings:', error);
    throw error;
  }
};
```

### 5.3 Create Listings Screen
Create `src/screens/ListingsScreen.js`:
```javascript
import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  FlatList,
  StyleSheet,
  Image,
  TouchableOpacity,
  ActivityIndicator,
} from 'react-native';
import { getListings } from '../services/api';

const ListingsScreen = ({ navigation }) => {
  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchListings();
  }, []);

  const fetchListings = async () => {
    try {
      const data = await getListings();
      setListings(data);
    } catch (err) {
      setError('Failed to load listings');
    } finally {
      setLoading(false);
    }
  };

  const renderListing = ({ item }) => (
    <TouchableOpacity style={styles.listingCard}>
      <Image source={{ uri: item.photo_main }} style={styles.listingImage} />
      <View style={styles.listingInfo}>
        <Text style={styles.listingTitle}>{item.title}</Text>
        <Text style={styles.listingPrice}>${item.price}</Text>
        <Text style={styles.listingAddress}>{item.address}</Text>
        <Text style={styles.listingDetails}>
          {item.bedrooms} bed • {item.bathrooms} bath • {item.sqft} sqft
        </Text>
      </View>
    </TouchableOpacity>
  );

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#0000ff" />
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.center}>
        <Text style={styles.errorText}>{error}</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <FlatList
        data={listings}
        renderItem={renderListing}
        keyExtractor={(item) => item.id.toString()}
        contentContainerStyle={styles.list}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  errorText: {
    color: 'red',
    fontSize: 16,
  },
  list: {
    padding: 10,
  },
  listingCard: {
    backgroundColor: 'white',
    borderRadius: 10,
    overflow: 'hidden',
    marginBottom: 15,
    elevation: 3,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
  },
  listingImage: {
    width: '100%',
    height: 200,
  },
  listingInfo: {
    padding: 15,
  },
  listingTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 5,
  },
  listingPrice: {
    fontSize: 16,
    color: '#2ecc71',
    fontWeight: 'bold',
    marginBottom: 5,
  },
  listingAddress: {
    fontSize: 14,
    color: '#666',
    marginBottom: 5,
  },
  listingDetails: {
    fontSize: 12,
    color: '#999',
  },
});

export default ListingsScreen;
```

### 5.4 Update App.js
Replace your App.js content:
```javascript
import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import ListingsScreen from './src/screens/ListingsScreen';

const Stack = createStackNavigator();

export default function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator>
        <Stack.Screen 
          name="Listings" 
          component={ListingsScreen}
          options={{ title: 'Free Real Estate' }}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
```

---

## Step 6: Running Both Projects

### 6.1 Start Django Server
1. In PyCharm, activate your virtual environment
2. Run Django server:
   ```bash
   python manage.py runserver 0.0.0.0:8000
   ```
   Note: Using `0.0.0.0` allows your mobile app to access it from your device

### 6.2 Find Your Computer's IP
Open PowerShell and run:
```powershell
ipconfig
```
Look for your IPv4 Address (usually something like 192.168.x.x)

### 6.3 Update API URL
In `src/services/api.js`, replace `YOUR_COMPUTER_IP` with your actual IP address.

### 6.4 Start React Native App
1. Start Metro bundler:
   ```bash
   npm start
   ```
2. In a new terminal, run on Android:
   ```bash
   npm run android
   ```

---

## Step 7: Development Workflow

### 7.1 Efficient Development Setup
1. **Use PyCharm's Split View**: 
   - Right-click on editor tab → Split → Split Right
   - Keep Django code on left, React Native on right

2. **Hot Reload**:
   - Django: Auto-reloads on save
   - React Native: Press 'r' in Metro terminal or shake device to open menu

3. **Debugging**:
   - Django: Use PyCharm's debugger
   - React Native: Use Chrome DevTools (press 'd' in Metro terminal)

### 7.2 Tips for Simultaneous Development
- Keep API contracts simple
- Test API endpoints with Postman before implementing in mobile
- Use console.log extensively in React Native for debugging
- Commit changes separately for each project

---

## Step 8: Common Issues and Solutions

### 8.1 "Network request failed" Error
- Ensure Django server is running on `0.0.0.0:8000`
- Check that your firewall allows connections on port 8000
- Verify your IP address is correct

### 8.2 Metro bundler issues
- Clear Metro cache: `npm start -- --reset-cache`
- Clear npm cache: `npm cache clean --force`

### 8.3 Android build fails
- Check Android SDK installation
- Ensure ANDROID_HOME environment variable is set
- Try: `cd android && ./gradlew clean`

### 8.4 Images not loading
- Django must serve media files properly
- Check Django settings for MEDIA_URL and MEDIA_ROOT
- Ensure images are accessible via browser at `http://YOUR_IP:8000/media/...`

---

## Next Steps

Once you have the basic listings page working, you can gradually add:
- Pull-to-refresh functionality
- Listing details screen
- Search and filter capabilities
- User authentication
- Offline support

---

## Resources

- React Native Documentation: https://reactnative.dev/docs/getting-started
- React Navigation: https://reactnavigation.org/
- Django REST Framework: https://www.django-rest-framework.org/
- React Native Elements: https://reactnativeelements.com/

Remember to take it step by step, and don't hesitate to refer to the official documentation when you encounter issues!
