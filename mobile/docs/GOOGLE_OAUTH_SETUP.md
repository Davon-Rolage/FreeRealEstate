# Google OAuth Setup Guide for Mobile App

This guide walks you through configuring Google Sign-In for the **FreeRealEstate** mobile app.

The implementation follows the same pattern as **SilaLingoMobile**:
- Mobile app uses `expo-auth-session` to initiate the Google OAuth flow
- After the user grants permission, Google returns an `access_token`
- The mobile app sends this token to the Django backend (`/accounts/api/social/google/`)
- The backend verifies the token with Google, finds or creates the user via **django-allauth**, and returns a DRF auth token
- The mobile app stores the token and logs the user in

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Google Cloud Console Setup](#google-cloud-console-setup)
   - [Create a Project](#create-a-project)
   - [Configure OAuth Consent Screen](#configure-oauth-consent-screen)
   - [Create OAuth 2.0 Credentials](#create-oauth-20-credentials)
3. [Backend Configuration](#backend-configuration)
   - [Environment Variables](#backend-environment-variables)
   - [Django Admin SocialApp](#django-admin-socialapp)
4. [Mobile Configuration](#mobile-configuration)
   - [Environment Variables](#mobile-environment-variables)
   - [Android Intent Filter](#android-intent-filter)
5. [Testing the Flow](#testing-the-flow)
6. [Troubleshooting](#troubleshooting)

---

## Prerequisites

- Access to [Google Cloud Console](https://console.cloud.google.com/)
- Django backend running and accessible from your mobile device
- Expo CLI installed (`npm install -g expo-cli`)

---

## Google Cloud Console Setup

### Create a Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click the project selector at the top and choose **New Project**
3. Enter a project name (e.g., `FreeRealEstate`) and click **Create**
4. Make sure the new project is selected in the project selector

### Configure OAuth Consent Screen

1. Navigate to **APIs & Services > OAuth consent screen**
2. Select **External** (or **Internal** if you have a Google Workspace) and click **Create**
3. Fill in the required fields:
   - **App name**: `FreeRealEstate`
   - **User support email**: Your email
   - **Developer contact information**: Your email
4. Click **Save and Continue**
5. On the **Scopes** step, click **Add or Remove Scopes**
   - Add `.../auth/userinfo.email`
   - Add `.../auth/userinfo.profile`
   - Click **Update** and then **Save and Continue**
6. On the **Test users** step, add your own Google email address so you can test before publishing
7. Click **Save and Continue** and then **Back to Dashboard**

### Create OAuth 2.0 Credentials

You need **three** separate OAuth client IDs: one for Web, one for Android, and one for iOS.

#### 1. Web Application Client ID

1. Go to **APIs & Services > Credentials**
2. Click **Create Credentials > OAuth client ID**
3. Select **Web application**
4. Enter a name: `Freerealestate Web`
5. Under **Authorized redirect URIs**, add:
   - `https://auth.expo.io/@your-expo-username/freerealestate99` (for Expo Go development)
   - Your production web redirect URI (if applicable)
6. Click **Create**
7. Copy the **Client ID** (looks like `123-abc.apps.googleusercontent.com`)

#### 2. Android Client ID

1. Click **Create Credentials > OAuth client ID** again
2. Select **Android**
3. Enter a name: `Freerealestate Android`
4. **Package name**: Must match your Expo app package name exactly:
   ```
   com.anonymous.FreeRealEstateMobile
   ```
   > If you change the package name in `app.json` later, you must create a new Android client ID.
5. **SHA-1 certificate fingerprint**:
   - For **Expo Go / development**, run:
     ```bash
     npx expo fetch:android:hashes
     ```
     This prints the SHA-1 for Expo's development keystore. Use the **Google Certificate Fingerprint**.
   - For **production (EAS Build)**, you need the SHA-1 from your production keystore. You can get it from the Google Play Console or your signing certificate.
6. Click **Create**
7. Copy the **Client ID**

#### 3. iOS Client ID

1. Click **Create Credentials > OAuth client ID** again
2. Select **iOS**
3. Enter a name: `Freerealestate iOS`
4. **Bundle ID**: Must match your iOS bundle identifier. For Expo, this defaults to your package name:
   ```
   com.anonymous.FreeRealEstateMobile
   ```
   > Check `app.json` under `ios.bundleIdentifier` if you have customized it.
5. Click **Create**
6. Copy the **Client ID**

---

## Backend Configuration

### Backend Environment Variables

Add these to your Django `.env` file (in the project root, not the mobile folder):

```env
# Google OAuth (already used by django-allauth web flow)
GOOGLE_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-web-client-secret
```

> The mobile API endpoint (`/accounts/api/social/google/`) verifies the Google access token directly with Google's API, so it does not strictly need the `GOOGLE_CLIENT_SECRET`. However, the web-based allauth flow still uses these values, so keep them configured.

### Django Admin SocialApp

If you want allauth to properly link the `SocialAccount` record to a `SocialApp` in the database:

1. Go to Django Admin (`/admin/`)
2. Navigate to **Social Accounts > Social applications**
3. Click **Add social application**
4. Fill in:
   - **Provider**: Google
   - **Name**: Google
   - **Client id**: Your **Web** client ID
   - **Secret key**: Your **Web** client secret
   - **Sites**: Select your site (usually `example.com` or your domain)
5. Click **Save**

> This step is optional. The mobile API endpoint works even without a database `SocialApp` because it verifies the token directly with Google.

---

## Mobile Configuration

### Mobile Environment Variables

Create a file at `mobile/.env` (copy from `mobile/.env.example`):

```env
EXPO_PUBLIC_API_URL=http://192.168.1.36:8000

EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
EXPO_PUBLIC_GOOGLE_ANDROID_CLIENT_ID=your-android-client-id.apps.googleusercontent.com
EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID=your-ios-client-id.apps.googleusercontent.com
```

> **Important**: `EXPO_PUBLIC_API_URL` must be accessible from your mobile device. Use your computer's local IP address (e.g., `http://192.168.1.36:8000`) instead of `localhost`, because `localhost` refers to the phone itself, not your computer.

### Android Intent Filter (Standalone Builds)

For **standalone Android builds** (EAS Build or `expo run:android`), Google needs to redirect back to your app after authentication. The redirect URI format is:

```
com.googleusercontent.apps.<CLIENT_ID_PART>:/oauth2redirect
```

For example, if your Android client ID is `123456789-abc123def456.apps.googleusercontent.com`, the redirect URI is:

```
com.googleusercontent.apps.123456789-abc123def456:/oauth2redirect
```

To handle this in an Expo managed project, you need to add an intent filter to `app.json`:

```json
{
  "expo": {
    "android": {
      "intentFilters": [
        {
          "action": "VIEW",
          "data": [
            {
              "scheme": "com.googleusercontent.apps.YOUR_ANDROID_CLIENT_ID_PART"
            }
          ],
          "category": ["BROWSABLE", "DEFAULT"]
        }
      ]
    }
  }
}
```

> Replace `YOUR_ANDROID_CLIENT_ID_PART` with the part before `.apps.googleusercontent.com`.

**If you use `expo prebuild` or a bare workflow**, you can alternatively edit `android/app/src/main/AndroidManifest.xml` directly and add the intent filter to `MainActivity`, exactly like in SilaLingoMobile.

### iOS Configuration

For iOS, `expo-auth-session` uses your bundle identifier as the redirect scheme automatically. No additional intent filter configuration is needed in `app.json`.

If you use a custom iOS client ID, ensure the bundle ID in Google Cloud Console matches your app's bundle identifier.

---

## Testing the Flow

### 1. Start the Django Backend

```bash
# From the project root
python manage.py runserver 0.0.0.0:8000
```

> Use `0.0.0.0` so the server is accessible from your local network.

### 2. Start the Mobile App

```bash
# From the mobile directory
cd mobile
npx expo start
```

### 3. Test on a Device

- Open the app in **Expo Go** on your physical device
- Go to the **Profile** tab
- Tap **Continue with Google**
- Select your Google account
- You should be logged in and see your profile

### 4. Check the Backend Logs

If something goes wrong, check the Django console and the mobile app's Metro bundler logs for errors like:
- `Invalid Google access token`
- `Network error`
- `Google sign-in failed: no access token received`

---

## Troubleshooting

### "Google sign-in failed: no access token received"

- Make sure you are using a **physical device** or the **iOS Simulator**. Android emulators can have issues with Google OAuth.
- Check that your Google Cloud Console project has the correct OAuth consent screen configured and your email is added as a test user.

### "Invalid or expired Google access token"

- The token from Google expired before it reached the backend. This is rare but can happen on slow networks.
- Try signing in again.

### "Network error"

- Your phone cannot reach the Django backend. Verify:
  - Both devices are on the same Wi-Fi network
  - `EXPO_PUBLIC_API_URL` uses your computer's IP, not `localhost`
  - Django is running with `runserver 0.0.0.0:8000`
  - Windows Firewall / Mac Firewall is not blocking port 8000

### Android: Redirect doesn't return to the app

- Ensure the `androidClientId` is correctly set in `.env`
- Ensure the **SHA-1 fingerprint** in Google Cloud Console matches your app's signing certificate
- For Expo Go, the Expo proxy handles the redirect. For standalone builds, ensure the intent filter is configured in `app.json` or `AndroidManifest.xml`

### iOS: "invalid_request" or "redirect_uri_mismatch"

- Ensure the **Bundle ID** in Google Cloud Console exactly matches your iOS bundle identifier
- Check that `iosClientId` is set in `.env`

### Tests Fail After Changes

Run the test suite from the `mobile` directory:

```bash
cd mobile
npm test
```

If you see errors about missing modules, run:

```bash
cd mobile
npm install
```

---

## Files Changed Summary

| File | Change |
|------|--------|
| `apps/accounts/views.py` | Added `api_google_login` view |
| `apps/accounts/urls.py` | Added `/accounts/api/social/google/` endpoint |
| `mobile/package.json` | Added `expo-auth-session`, `expo-crypto`, `react-native-svg` |
| `mobile/contexts/AuthContext.tsx` | Added `socialLogin` method |
| `mobile/contexts/GoogleAuthContext.tsx` | **New** - Handles Google OAuth flow |
| `mobile/hooks/useGoogleAuth.ts` | **New** - Thin hook wrapper |
| `mobile/components/GoogleSignInButton.tsx` | **New** - Google sign-in button UI |
| `mobile/app/_layout.tsx` | Wrapped app in `GoogleAuthProvider` |
| `mobile/app/(tabs)/profile.tsx` | Added Google Sign-In button to login form |
| `mobile/jest.setup.js` | Added mocks for `expo-auth-session` and `expo-crypto` |
| `mobile/.env.example` | **New** - Example environment variables |
| `mobile/docs/GOOGLE_OAUTH_SETUP.md` | **New** - This guide |

---

## Security Notes

- Never commit real `.env` files to Git. `mobile/.env` should be in `.gitignore`.
- The Google Client IDs are public by design (they are embedded in the app), but the **Client Secret** must remain server-side only.
- The backend verifies every Google access token directly with Google's API before issuing a DRF token, so fake tokens cannot be used.
