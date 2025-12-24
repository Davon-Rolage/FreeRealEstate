import {Platform} from 'react-native';

// Get API URL from environment or use default
const getApiBaseUrl = () => {
  // For web, we can use relative URL or environment variable
  if (Platform.OS === 'web') {
    return process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000';
  }
  // For mobile, use the ngrok URL from .env
  // In Expo, environment variables must be prefixed with EXPO_PUBLIC_
  return process.env.EXPO_PUBLIC_API_URL || 'https://151f82f56d8f.ngrok-free.app';
};

// API configuration
export const API_CONFIG = {
  BASE_URL: getApiBaseUrl(),
  
  // API endpoints
  // Note: listings URLs are under 'properties/' prefix in Django URLs
  ENDPOINTS: {
    PROPERTY_COUNT: '/properties/api/properties/count/',
    PROPERTIES_LIST: '/properties/api/properties/',
    FAVORITE_PROPERTIES: '/properties/api/properties/favorites/',
    RECENT_PROPERTIES: '/properties/api/properties/recent/',
    MY_PROPERTIES: '/properties/api/properties/my-properties/',
    PROPERTY_DETAIL: (id: number) => `/properties/api/properties/${id}/`,
  }
};

// Docker & Ngrok Explanation:
// ===========================
// Docker: Your Django app runs inside a Docker container.
//         Port 15051 on your machine is mapped to port 8000 inside the container.
//         So: http://192.168.1.36:15051 -> Docker container -> Django on port 8000
//
// Ngrok: Creates a public URL that tunnels to your local server.
//         Useful when:
//         - Testing on real devices outside your network
//         - When your mobile network blocks local IPs
//         - When you need HTTPS (ngrok provides it automatically)
//
// To use ngrok with Docker:
// 1. Install ngrok: npm install -g ngrok
// 2. Run: ngrok http 15051  (NOT 8000, because Docker exposes 15051)
// 3. Update BASE_URL to the ngrok URL (e.g., https://abc123.ngrok.io)
