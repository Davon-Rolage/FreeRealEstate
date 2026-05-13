/**
 * Validate that the mobile app is configured correctly for production builds.
 *
 * This script is run in CI to ensure:
 * 1. EXPO_PUBLIC_API_URL is set and uses HTTPS
 * 2. Required environment variables are present
 */

const requiredVars = [
  'EXPO_PUBLIC_API_URL',
];

const recommendedVars = [
  'EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID',
  'EXPO_PUBLIC_BRAND_NAME',
];

let hasErrors = false;

console.log('=== Production Config Validation ===\n');

// Check required variables
for (const key of requiredVars) {
  const value = process.env[key];
  if (!value) {
    console.error(`❌ Missing required environment variable: ${key}`);
    hasErrors = true;
  } else {
    console.log(`✓ ${key} is set`);
  }
}

// Check recommended variables
for (const key of recommendedVars) {
  const value = process.env[key];
  if (!value) {
    console.warn(`⚠ Missing recommended environment variable: ${key}`);
  } else {
    console.log(`✓ ${key} is set`);
  }
}

// Validate HTTPS for production API URL
const apiUrl = process.env.EXPO_PUBLIC_API_URL;
if (apiUrl) {
  if (!apiUrl.startsWith('https://')) {
    console.error(`❌ EXPO_PUBLIC_API_URL must use HTTPS in production (got: ${apiUrl})`);
    hasErrors = true;
  } else {
    console.log(`✓ EXPO_PUBLIC_API_URL uses HTTPS: ${apiUrl}`);
  }
}

console.log('');

if (hasErrors) {
  console.error('Production config validation FAILED');
  process.exit(1);
} else {
  console.log('Production config validation PASSED');
  process.exit(0);
}
