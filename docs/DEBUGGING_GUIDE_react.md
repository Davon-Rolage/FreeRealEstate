# React Native Debugging Guide

## Best Ways to Debug and Share Issues

### 1. Using Metro/Console Logs
- **Console logs** appear in your terminal where you run `npm start`
- Use `console.log()`, `console.error()`, `console.warn()` in your code
- For React Native, you can also use `__DEV__ && console.log()` to only log in development

### 2. React Native Debugger
Install and use React Native Debugger for better inspection:
```bash
# Install
npm install -g react-native-debugger

# Run your app, then press Cmd+D (iOS) or Cmd+M (Android)
# Select "Debug with React Native Debugger"
```

### 3. Android Studio Logcat
For Android-specific issues:
1. Open Android Studio
2. Go to View → Tool Windows → Logcat
3. Filter by your app package name
4. Look for errors/warnings

### 4. Network Debugging
To debug API issues:
- Use Chrome DevTools: `chrome://inspect`
- For Android: Use Charles Proxy or Wireshark
- Check network requests in React Native Debugger's Network tab

### 5. Sharing Issues with AI Assistant

When you encounter an error, please share:

1. **Console Output**:
   - Full error message
   - Stack trace if available
   - Any console.log() output

2. **Screenshots**:
   - Error screen on device
   - Metro bundler console
   - Logcat output (for Android)

3. **Code Context**:
   - What action triggered the error?
   - What API endpoint are you calling?
   - Current state of the app (logged in/out, etc.)

4. **Environment Info**:
   - Platform (iOS/Android)
   - Device/emulator details
   - Node.js version (`node -v`)
   - React Native version

### 6. Common Error Patterns

**JSON Parse Error: Unexpected character '<'**
- Usually means server returned HTML instead of JSON
- Check if:
  - API URL is correct
  - Server is running
  - CORS is configured properly
  - Authentication headers are correct

**Network Request Failed**
- Check:
  - API URL in config/api.ts
  - Network connectivity
  - Firewall/proxy settings
  - ngrok tunnel if using one

**Metro Bundler Issues**
- Try:
  ```bash
  npm start -- --reset-cache
  # or
  npx react-native start --reset-cache
  ```

### 7. Quick Debug Commands

```bash
# Clear React Native cache
npx react-native start --reset-cache

# Clear Android build
cd android && ./gradlew clean && cd ..

# Reinstall dependencies
rm -rf node_modules && npm install

# Clear AsyncStorage (if needed)
# In your app: AsyncStorage.clear()
```

### 8. Tips for Sharing Errors

1. **Copy full error messages**, not just "it doesn't work"
2. **Include the code that caused the error**
3. **Show what you expected vs what happened**
4. **Mention what you've already tried**
5. **For API errors, show the request and response**

Example of good error report:
```
Error: "JSON Parse error: Unexpected character: <"
When: Trying to login with correct credentials
API: POST https://my-api.com/accounts/api/login/
Expected: JSON response with token
Got: HTML error page (see console output)
Console shows: "Login response text: <!DOCTYPE html>..."
```

### 9. Using Flipper (Optional)

Flipper is a debugging platform by Facebook:
```bash
# Install
brew install flipper  # macOS
# or download from https://flipper.dev

# Run
flipper
# Then in your app: Cmd+D (iOS) or Cmd+M (Android) → Open Debugger
```
