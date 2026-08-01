# Mobile App Development & Deployment Guide

## Quick Start (Development)

```bash
cd mobile

# Install dependencies
npm install

# Start the Expo development server
npx expo start

# Or start with clearing the cache
npx expo start --clear
```

### Prerequisites
- Node.js 18+ (check with `node -v`)
- EAS CLI: `npm install -g eas-cli`
- For iOS: macOS with Xcode
- For Android: Android Studio with SDK

### Environment Variables

Create `mobile/.env`:

```bash
EXPO_PUBLIC_API_URL=http://localhost:15050
EXPO_PUBLIC_BRAND_NAME="FreeRealEstate"
EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
EXPO_PUBLIC_GOOGLE_ANDROID_CLIENT_ID=your-android-client-id.apps.googleusercontent.com
EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID=your-ios-client-id.apps.googleusercontent.com
```

For Android emulator, the backend is reached via `10.0.2.2` (the host loopback):
```bash
EXPO_PUBLIC_API_URL=http://10.0.2.2:15050
```

For a physical device, use your machine's LAN IP:
```bash
EXPO_PUBLIC_API_URL=http://192.168.1.XXX:15050
```

For external access, use ngrok:
```bash
ngrok http 15050
# Then set EXPO_PUBLIC_API_URL=https://your-ngrok-url.ngrok.io
```

---

## Running on Device / Simulator

### iOS Simulator
```bash
npx expo start --ios
```

### Android Emulator
```bash
npx expo start --android
```

### Physical Device
1. Install **Expo Go** from App Store / Play Store
2. Scan the QR code shown in the terminal
3. Make sure your phone and computer are on the same WiFi

---

## Production Build

### EAS Build (Recommended)

```bash
# Log in to Expo
eas login

# Development build (for testing with native modules)
eas build --profile development --platform android

# Preview build (internal distribution APK)
eas build --profile preview --platform android

# Production build (APK for sideloading / AAB for Play Store)
eas build --profile production --platform android
```

### Build Profiles (`eas.json`)

| Profile | Purpose | Output |
|---------|---------|--------|
| `development` | Debugging with native modules | Development client |
| `preview` | Internal testing | APK (sideload) |
| `production` | Release | APK (configurable to AAB) |

### Environment Variables on EAS

`EXPO_PUBLIC_*` variables must be set as EAS environment variables before building. Local `.env` is **not** uploaded automatically.

```bash
eas env:create --name EXPO_PUBLIC_API_URL --value "https://example.com" --environment production --scope project --type string
```

Required variables for production:
- `EXPO_PUBLIC_API_URL`
- `EXPO_PUBLIC_API_BASE_URL`
- `EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID`
- `EXPO_PUBLIC_GOOGLE_ANDROID_CLIENT_ID`
- `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID`

> **Visibility:** Always select **Plain text** for `EXPO_PUBLIC_*` variables. They are embedded into the client JS bundle and are public by design.

### Local Build (Advanced)

```bash
# Android release APK (requires local signing keystore)
npx expo run:android --variant release

# iOS
npx expo run:ios --configuration Release
```

---

## Web Deployment

```bash
cd mobile
npx expo export --platform web

# Serve locally for testing
npx serve dist

# Or deploy to any static host (Vercel, Netlify, etc.)
```

---

## Google Play Store Deployment

### 1. Prerequisites
- Google Play Developer account ($25 one-time fee)
- Release AAB (set `android.buildType: "app-bundle"` in `eas.json`)
- Privacy policy URL
- Store listing assets (screenshots, icon, feature graphic)

### 2. Build AAB for Play Store

Update `eas.json`:
```json
{
  "production": {
    "autoIncrement": true,
    "channel": "production",
    "android": {
      "buildType": "app-bundle"
    }
  }
}
```

Then build:
```bash
eas build --profile production --platform android
```

### 3. Upload to Play Console
1. Go to [Google Play Console](https://play.google.com/console)
2. Create app → fill in details
3. **Release** → **Production** → **Create new release**
4. Upload the `.aab` file from EAS Build
5. Fill release notes and roll out

### 4. Google OAuth for Release

Your **Android client ID** in Google Cloud Console must have:
- **Package name:** `com.anonymous.FreeRealEstateMobile`
- **SHA-1 fingerprint:** Your **release** signing certificate

Get the fingerprint:
```bash
eas credentials
# Or if using your own keystore:
keytool -list -v -keystore your-release-key.keystore -alias your-alias
```

---

## Apple App Store Deployment

### 1. Prerequisites
- Apple Developer Program ($99/year)
- macOS with Xcode

### 2. Build and Submit
```bash
eas build --profile production --platform ios
```

Or manually via Xcode:
1. `npx expo prebuild -p ios`
2. Open `ios/FreeRealEstate.xcworkspace` in Xcode
3. Product → Archive → Distribute App → App Store Connect

---

## APK Distribution (Direct Download)

### Serve APK via Django / Nginx

1. Configure Nginx MIME type for `.apk`:

```nginx
location /static/mobile/ {
    alias /path/to/your/project/static/mobile/;
    expires 30d;
    add_header Cache-Control "public, immutable";

    location ~* \.apk$ {
        add_header Content-Type application/vnd.android.package-archive;
        add_header Content-Disposition "attachment";
    }
}
```

2. Copy the APK after building:
```bash
cp your-build.apk static/mobile/FreeRealEstate-v1.0.0.apk
python manage.py collectstatic
```

---

## Production Checklist

Before every production release, verify:

- [ ] `EXPO_PUBLIC_API_URL` points to production backend (`https://example.com`)
- [ ] EAS environment variables are set for `production`
- [ ] Google OAuth client IDs are production keys with correct SHA-1
- [ ] `app.config.js` version is bumped
- [ ] `eas.json` has `channel: "production"` and correct `buildType`
- [ ] Backend `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` include production domain
- [ ] Backend `DEBUG=False`
- [ ] Run `npm audit` and fix critical vulnerabilities
- [ ] Test on a physical device (not just simulator)
- [ ] Test in airplane mode → app shows proper error states
- [ ] Test dark mode and light mode

---

## Architecture Overview

```
mobile/
├── app/                    # Expo Router file-based routing
│   ├── (tabs)/             # Bottom tab navigator screens
│   ├── property/           # Property detail screens
│   ├── register.tsx        # Account registration
│   └── user-profile/       # User dashboard screens
├── components/             # Reusable UI components
├── config/
│   ├── api.ts              # API endpoints & URL builder
│   └── constants.ts        # App constants
├── contexts/               # React Context providers
│   ├── AuthContext.tsx     # Authentication state
│   ├── GoogleAuthContext.tsx # Google OAuth flow
│   └── ThemeContext.tsx    # Dark/light mode
├── hooks/                  # Custom React hooks
├── lib/
│   └── api-client.ts       # HTTP client with timeout & auth
├── styles/                 # Shared styles
└── types/                  # TypeScript type definitions
```

---

## Common Issues

### "Network request failed" on Android
- Emulator: use `10.0.2.2:15050`, not `localhost`
- Physical device: use your computer's LAN IP
- Ensure backend `ALLOWED_HOSTS` includes the requesting host

### Google Sign-In fails in production
- Verify Android client ID SHA-1 matches your **release** keystore
- Verify `android.package` in `app.config.js` matches Google Console exactly
- Check `expo-auth-session` redirect URI handling in `GoogleAuthContext.tsx`

### EAS Build fails
```bash
# Clear all caches
npx expo prebuild --clean
npx expo start --clear
```

---

## Push to Production Workflow

1. **Bump version** in `app.config.js`
2. **Run tests & lint:**
   ```bash
   npm run lint
   npm test -- --watchAll=false
   ```
3. **Set EAS env vars:**
   ```bash
   eas env:create --name EXPO_PUBLIC_API_URL --value "https://example.com" --environment production --scope project --type string
   ```
4. **Build:**
   ```bash
   eas build --profile production --platform android
   eas build --profile production --platform ios
   ```
5. **Submit to stores:**
   ```bash
   eas submit --platform android
   eas submit --platform ios
   ```

---

## Related Docs

- [TESTING_GUIDE.md](./TESTING_GUIDE.md)
