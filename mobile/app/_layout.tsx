import {DarkTheme, DefaultTheme, ThemeProvider as NavigationThemeProvider} from '@react-navigation/native';
import {Stack} from 'expo-router';
import {StatusBar} from 'expo-status-bar';
import 'react-native-reanimated';

import {AuthProvider} from '../contexts/AuthContext';
import {GoogleAuthProvider} from '../contexts/GoogleAuthContext';
import {ThemeProvider, useTheme} from '../contexts/ThemeContext';

export const unstable_settings = {
  anchor: '(tabs)',
};

export default function RootLayout() {
  return (
    <AuthProvider>
      <GoogleAuthProvider>
        <ThemeProvider>
          <RootLayoutNav />
        </ThemeProvider>
      </GoogleAuthProvider>
    </AuthProvider>
  );
}

function RootLayoutNav() {
  const { colorScheme } = useTheme();

  return (
    <NavigationThemeProvider value={colorScheme === 'dark' ? DarkTheme : DefaultTheme}>
      <Stack>
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="modal" options={{ presentation: 'modal', title: 'Modal' }} />
      </Stack>
      <StatusBar style="auto" />
    </NavigationThemeProvider>
  );
}
