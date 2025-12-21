// API configuration
export const API_CONFIG = {
  // Django is running in Docker on port 15051
  // Use your machine's IP address for Android emulator/device
  // Your IP is 192.168.86.1
  BASE_URL: 'https://8e1da79a9b71.ngrok-free.app',
  
  // API endpoints
  // Note: listings URLs are under 'properties/' prefix in Django URLs
  ENDPOINTS: {
    PROPERTY_COUNT: '/properties/api/properties/count/',
    PROPERTIES_LIST: '/properties/api/properties/',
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
