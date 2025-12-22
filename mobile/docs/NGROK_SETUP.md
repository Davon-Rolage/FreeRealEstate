# Ngrok Setup for Mobile Development

## When to Use Ngrok
- When using mobile hotspot (phone provides internet to laptop)
- When working on different WiFi networks frequently
- When testing on real devices outside your local network

## Installation
```bash
npm install -g ngrok
```

## Usage
1. Start ngrok (pointing to Docker port):
   ```bash
   ngrok http 15051
   ```

2. Copy the HTTPS URL from ngrok output (e.g., https://abc123.ngrok.io)

3. Update your React Native config:
   ```javascript
   // config/api.ts
   BASE_URL: 'https://abc123.ngrok.io',
   ```

4. No need to update Django ALLOWED_HOSTS - ngrok handles it!

## Tips
- Use HTTPS URL (more reliable than HTTP)
- Free ngrok URLs change each session
- For persistent URLs, upgrade to paid ngrok plan
