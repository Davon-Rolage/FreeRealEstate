# Mobile App Deployment Guide

This guide covers the steps to deploy your React Native mobile app to production, including GitHub deployment, web server configuration, and publishing to app stores.

## Table of Contents
1. [Pre-deployment Checklist](#pre-deployment-checklist)
2. [GitHub Deployment](#github-deployment)
3. [Building for Production](#building-for-production)
4. [Web Server Configuration](#web-server-configuration)
5. [Google Play Store Deployment](#google-play-store-deployment)
6. [Apple App Store Deployment](#apple-app-store-deployment)
7. [APK Distribution](#apk-distribution)

## Pre-deployment Checklist

Before deploying your mobile app, ensure:

- [ ] All features are tested and working
- [ ] App is optimized for production (minified code, optimized images)
- [ ] Environment variables are properly configured for production
- [ ] API endpoints point to production server
- [ ] Error tracking and analytics are configured
- [ ] App icons and splash screens are properly set
- [ ] Version number is updated (following semantic versioning)
- [ ] Legal documents (privacy policy, terms of service) are ready
- [ ] Store listing assets (screenshots, descriptions) are prepared

## GitHub Deployment

### 1. Finalize Your Code

```bash
# Ensure you're on the main branch
git checkout main

# Pull latest changes
git pull origin main

# Check status
git status
```

### 2. Update Version Information

Update the version in your mobile app's configuration files:

- For React Native: `app.json` or `package.json`
- For Android: `android/app/build.gradle`
- For iOS: `ios/YourApp/Info.plist`

### 3. Commit and Push Changes

```bash
# Add all changes
git add .

# Commit with a descriptive message
git commit -m "feat: Prepare mobile app for production deployment v1.0.0"

# Push to GitHub
git push origin main

# Create and push a release tag
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0
```

### 4. Create GitHub Release (Optional)

1. Go to your repository on GitHub
2. Click "Releases" → "Create a new release"
3. Choose the tag you just pushed
4. Add release notes
5. Attach built APK/IPA files if desired

## Building for Production

### Prerequisites

Ensure you have the required tools installed:
- Node.js and npm/yarn
- React Native CLI
- Android Studio (for Android)
- Xcode (for iOS, macOS only)

### Building Android APK

```bash
# Navigate to mobile directory
cd mobile

# Install dependencies
npm install

# Clean previous builds
cd android
./gradlew clean

# Build release APK
./gradlew assembleRelease

# Find the APK at: android/app/build/outputs/apk/release/app-release.apk
```

### Building Android App Bundle (Recommended for Play Store)

```bash
# Build release AAB
./gradlew bundleRelease

# Find the AAB at: android/app/build/outputs/bundle/release/app-release.aab
```

### Building iOS (macOS only)

```bash
# Navigate to mobile directory
cd mobile

# Install iOS dependencies
cd ios && pod install && cd ..

# Build for production
npx react-native run-ios --configuration Release

# Or build via Xcode:
# 1. Open ios/YourApp.xcworkspace in Xcode
# 2. Select "Any iOS Device" as target
# 3. Product → Archive
# 4. Distribute App from Organizer window
```

## Web Server Configuration

### Serving APK Files via Nginx

To serve APK files from your Django website, configure Nginx to handle the MIME type correctly:

1. Edit your Nginx configuration:

```nginx
# Add to your server block in /etc/nginx/sites-available/your-site
location /static/mobile/ {
    alias /path/to/your/project/static/mobile/;
    expires 30d;
    add_header Cache-Control "public, immutable";
    
    # Ensure proper MIME type for APK files
    location ~* \.apk$ {
        add_header Content-Type application/vnd.android.package-archive;
        add_header Content-Disposition "attachment";
    }
}
```

2. Test and reload Nginx:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

### Django Configuration

1. Create a directory for mobile files:

```bash
mkdir -p static/mobile
```

2. Add the APK file to this directory after building:

```bash
cp android/app/build/outputs/apk/release/app-release.apk static/mobile/PeeraphatProperty99-v1.0.0.apk
```

3. Collect static files:

```bash
python manage.py collectstatic
```

## Google Play Store Deployment

### 1. Create a Google Play Developer Account

1. Go to [Google Play Console](https://play.google.com/console)
2. Pay the one-time registration fee ($25)
3. Complete your account details

### 2. Prepare Your Store Listing

1. App name and description
2. Screenshots (minimum 2, maximum 8)
3. High-res app icon (512x512 px)
4. Feature graphic (1024x500 px)
5. Privacy policy URL
6. Content rating questionnaire

### 3. Upload Your App

1. Go to "All apps" → "Create app"
2. Fill in app details
3. In the "Release" section:
   - Select "Production" track
   - Click "Create new release"
   - Upload your AAB file (not APK)
   - Fill in release notes
   - Save and roll out

### 4. Complete Store Setup

1. Set pricing and distribution
2. Complete content rating
3. Provide privacy policy
4. Complete app content
5. Submit for review

### 5. Review Process

- Initial review: 1-3 days
- Updates: Usually within a few hours
- You'll receive email notifications for any issues

## Apple App Store Deployment

### 1. Apple Developer Program

1. Join the [Apple Developer Program](https://developer.apple.com/programs/) ($99/year)
2. Enroll your organization or individual account

### 2. Prepare App Store Connect

1. Go to [App Store Connect](https://appstoreconnect.apple.com)
2. Click "My Apps" → "+"
3. Fill in app information

### 3. Build and Upload with Xcode

1. Open your project in Xcode
2. Select your target → "Signing & Capabilities"
3. Ensure you have a distribution certificate
4. Product → Archive
5. In Organizer: "Distribute App"
6. Choose "App Store Connect"
7. Follow the prompts to upload

### 4. Complete App Store Information

1. App metadata and descriptions
2. Screenshots for all device sizes
3. App privacy details
4. Age ratings
5. Pricing and availability

### 5. Submit for Review

- Review time: 24-48 hours typically
- Can be longer for initial submissions

## APK Distribution

### Direct Distribution Options

1. **Website Download** (as you're implementing)
2. **Email Distribution**
3. **Third-party Stores** (Amazon Appstore, APKPure, etc.)
4. **Enterprise Distribution** (for internal company use)

### Best Practices for APK Distribution

1. **Enable "Install from Unknown Sources" Instructions**
   - Include clear instructions for Android 8.0+ users
   - Explain security implications

2. **Version Management**
   - Keep old versions available for rollback
   - Use clear version naming convention

3. **Security Considerations**
   - Sign your APK with a release key
   - Consider implementing certificate pinning
   - Add integrity checks

4. **Update Mechanism**
   - Implement in-app update checking
   - Notify users of new versions
   - Provide easy download links

## Post-Deployment Checklist

- [ ] Monitor app crashes and errors
- [ ] Set up analytics tracking
- [ ] Respond to user reviews and feedback
- [ ] Plan for regular updates
- [ ] Monitor API usage and costs
- [ ] Set up backup and recovery procedures

## Troubleshooting

### Common Issues

1. **APK won't install**
   - Check if "Unknown Sources" is enabled
   - Verify the APK is properly signed
   - Ensure sufficient storage space

2. **App crashes on startup**
   - Check ProGuard/R8 configuration
   - Verify production API endpoints
   - Review error logs

3. **Play Store rejection**
   - Read rejection reasons carefully
   - Common issues: permissions, content policy, metadata
   - Appeal if you believe the rejection is incorrect

## Resources

- [React Native Documentation](https://reactnative.dev/docs/getting-started)
- [Google Play Console Help](https://support.google.com/googleplay/android-developer)
- [App Store Connect Help](https://help.apple.com/app-store-connect/)
- [Android App Bundle Guide](https://developer.android.com/guide/app-bundle)

## Maintenance

- Regularly update dependencies
- Monitor deprecation warnings
- Plan for OS version updates
- Keep backup of signing keys
- Document all changes and updates

---

Last updated: January 2026
