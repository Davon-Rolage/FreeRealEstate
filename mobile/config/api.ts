import { Platform } from 'react-native';

/**
 * Ensures that a URL uses HTTPS protocol.
 * In production, Android blocks cleartext (HTTP) traffic by default.
 * In development, we preserve HTTP so local servers work.
 */
export const ensureHttps = (url: string | undefined): string => {
  if (!url) return '';
  if (__DEV__) {
    return url;
  }
  if (url.startsWith('http://')) {
    return url.replace('http://', 'https://');
  }
  return url;
};

/**
 * Get the API base URL based on the environment.
 *
 * Environment precedence:
 * 1. EXPO_PUBLIC_API_URL environment variable (set in EAS builds or local .env)
 * 2. Production default for release builds
 * 3. Platform-specific fallback for development
 *
 * Development notes:
 * - Android emulator uses 10.0.2.2 to reach the host machine
 * - iOS simulator uses localhost (the host machine)
 * - Docker maps host port 15051 to container port 8000
 */
const getApiBaseUrl = (): string => {
  // Use explicitly configured API URL if available
  if (process.env.EXPO_PUBLIC_API_URL) {
    return ensureHttps(process.env.EXPO_PUBLIC_API_URL);
  }

  // In production (non-dev client builds), use the production backend
  if (!__DEV__) {
    return 'https://silalingo.nebularium.space';
  }

  // Development: Android emulator cannot use localhost — it refers to the emulator itself
  if (Platform.OS === 'android') {
    return 'http://10.0.2.2:15051';
  }

  // iOS simulator or web: localhost refers to the host machine
  return 'http://localhost:15051';
};

// API configuration
export const API_CONFIG = {
  BASE_URL: getApiBaseUrl(),

  // API endpoints — kept in sync with Django URL configuration
  ENDPOINTS: {
    // Properties / Listings
    PROPERTY_COUNT: '/properties/api/properties/count/',
    PROPERTIES_LIST: '/properties/api/properties/',
    RECENT_PROPERTIES: '/properties/api/properties/recent/',
    FAVORITE_PROPERTIES: '/properties/api/properties/favorites/',
    MY_PROPERTIES: '/properties/api/properties/my-properties/',
    PROPERTY_DETAIL: (id: number) => `/properties/api/properties/${id}/`,
    FILTER_OPTIONS: '/properties/api/filter-options/',

    // Agents
    AGENTS_LIST: '/agents/api/agents/',
    AGENT_DETAIL: (id: number) => `/agents/api/agents/${id}/`,
    AGENT_DASHBOARD: '/agents/api/dashboard/',

    // Accounts / Auth
    LOGIN: '/accounts/api/login/',
    LOGOUT: '/accounts/api/logout/',
    REGISTER: '/accounts/api/register/',
    PROFILE: '/accounts/api/profile/',
    USER_STATS: '/accounts/api/stats/',
    GOOGLE_LOGIN: '/accounts/api/social/google/',

    // Favorites (web AJAX endpoints — use with appropriate auth headers)
    TOGGLE_FAVORITE: (listingId: number) => `/favorites/toggle/${listingId}/`,

    // Search
    SEARCH: '/search/',
    SEARCH_SUGGESTIONS: '/search/suggestions/',

    // Messaging
    MESSAGES: '/messages/',

    // Notifications
    NOTIFICATIONS: '/notifications/',
  },
};

/**
 * Build a fully-qualified API URL for a given endpoint path.
 */
export const buildUrl = (path: string): string => {
  const base = API_CONFIG.BASE_URL.replace(/\/$/, '');
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  return `${base}${cleanPath}`;
};

/**
 * Default headers for API requests.
 * Includes the ngrok skip header for development tunneling.
 */
export const defaultHeaders = (): Record<string, string> => ({
  'Content-Type': 'application/json',
  'ngrok-skip-browser-warning': 'true',
});

/**
 * Build authenticated headers when a token is available.
 */
export const authHeaders = (token: string | null): Record<string, string> => {
  const headers = defaultHeaders();
  if (token) {
    headers['Authorization'] = `Token ${token}`;
  }
  return headers;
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
