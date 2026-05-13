import React, {createContext, useContext, useEffect, useState} from 'react';
import {ActivityIndicator, Modal, View} from 'react-native';
import * as Google from 'expo-auth-session/providers/google';
import * as WebBrowser from 'expo-web-browser';

import {API_CONFIG, defaultHeaders} from '../config/api';
import {useAuth} from './AuthContext';

WebBrowser.maybeCompleteAuthSession();

interface GoogleAuthContextType {
  promptAsync: (() => Promise<any>) | null;
  loading: boolean;
  error: string | null;
}

const GoogleAuthContext = createContext<GoogleAuthContextType>({
  promptAsync: null,
  loading: false,
  error: null,
});

export const GoogleAuthProvider: React.FC<{children: React.ReactNode}> = ({children}) => {
  const {socialLogin} = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const webClientId = process.env.EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID;
  const androidClientId = process.env.EXPO_PUBLIC_GOOGLE_ANDROID_CLIENT_ID;
  const iosClientId = process.env.EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID;

  // expo-auth-session auto-generates the correct redirect URI based on the
  // platform and client ID. On Android it uses:
  // com.googleusercontent.apps.<CLIENT_ID>:/oauth2redirect/google
  // We let the library handle this automatically rather than constructing
  // it manually (the old manual code was missing the trailing /google).
  const [request, response, promptAsync] = Google.useAuthRequest({
    webClientId: webClientId || undefined,
    androidClientId: androidClientId || undefined,
    iosClientId: iosClientId || undefined,
  });

  useEffect(() => {
    if (!response) return;
    console.log('[GoogleAuth] response type:', response.type);
    if (response.type === 'success') {
      const accessToken = response.authentication?.accessToken;
      console.log('[GoogleAuth] accessToken present:', !!accessToken);
      if (accessToken) {
        handleToken(accessToken);
      } else {
        setError('Google sign-in failed: no access token received.');
      }
    } else if (response.type === 'error') {
      console.log('[GoogleAuth] error:', JSON.stringify(response.error));
      setError('Google sign-in failed. Please try again.');
    }
  }, [response]);

  async function handleToken(accessToken: string) {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.GOOGLE_LOGIN}`, {
        method: 'POST',
        headers: defaultHeaders(),
        body: JSON.stringify({access_token: accessToken}),
      });

      const data = await response.json();

      if (data.success) {
        await socialLogin(data.token, data.user, data.stats);
      } else {
        const detail = data.errors?.detail || data.errors?.non_field_errors?.[0] || 'Sign-in failed. Please try again.';
        setError(detail);
      }
    } catch (err: any) {
      console.error('[GoogleAuth] handleToken error:', err);
      setError('Network error. Please try again.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <GoogleAuthContext.Provider value={{promptAsync: request ? promptAsync : null, loading, error}}>
      {children}
      <Modal visible={loading} transparent={true} animationType="fade">
        <View style={{flex: 1, backgroundColor: 'rgba(0,0,0,0.5)', alignItems: 'center', justifyContent: 'center'}}>
          <ActivityIndicator size="large" color="#ffffff" />
        </View>
      </Modal>
    </GoogleAuthContext.Provider>
  );
};

export const useGoogleAuthContext = () => useContext(GoogleAuthContext);
