import React, {createContext, ReactNode, useContext, useEffect, useState} from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {API_CONFIG} from '../config/api';

interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  date_joined: string;
  profile_picture?: string;
  bio?: string;
  phone?: string;
  location?: string;
  is_agent: boolean;
  is_staff: boolean;
  is_superuser: boolean;
}

interface UserStats {
  properties_count: number;
  favorites_count: number;
  is_agent: boolean;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  userStats: UserStats | null;
  isLoading: boolean;
  login: (emailOrUsername: string, password: string) => Promise<{ success: boolean; error?: string }>;
  socialLogin: (token: string, user: User, stats: UserStats) => Promise<void>;
  logout: () => Promise<void>;
  updateUserStats: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [userStats, setUserStats] = useState<UserStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadStoredAuth();
  }, []);

  const loadStoredAuth = async () => {
    try {
      const storedToken = await AsyncStorage.getItem('auth_token');
      const storedUser = await AsyncStorage.getItem('auth_user');
      const storedStats = await AsyncStorage.getItem('auth_user_stats');
      
      if (storedToken && storedUser) {
        setToken(storedToken);
        setUser(JSON.parse(storedUser));
        if (storedStats) {
          setUserStats(JSON.parse(storedStats));
        }
        // Wait a bit for state to update before fetching stats
        setTimeout(() => {
          updateUserStatsWithToken(storedToken);
        }, 100);
      }
    } catch (error) {
      console.error('Error loading stored auth:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const login = async (emailOrUsername: string, password: string) => {
    try {
      console.log('Attempting login to:', `${API_CONFIG.BASE_URL}/accounts/api/login/`);
      
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.LOGIN}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          email_or_username: emailOrUsername,
          password: password,
        }),
      });

      console.log('Login response status:', response.status);
      console.log('Login response headers:', response.headers);

      // Get response text first to debug
      const responseText = await response.text();
      console.log('Login response text:', responseText);

      // Try to parse as JSON
      let data;
      try {
        data = JSON.parse(responseText);
      } catch (parseError) {
        console.error('Failed to parse response as JSON:', parseError);
        return { 
          success: false, 
          error: `Server returned non-JSON response (${response.status}): ${responseText.substring(0, 200)}...` 
        };
      }

      if (data.success) {
        setToken(data.token);
        setUser(data.user);
        setUserStats(data.stats);
        
        // Store in AsyncStorage
        await AsyncStorage.setItem('auth_token', data.token);
        await AsyncStorage.setItem('auth_user', JSON.stringify(data.user));
        
        return { success: true };
      } else {
        return { success: false, error: data.errors?.detail || data.errors?.non_field_errors?.[0] || 'Login failed' };
      }
    } catch (error) {
      console.error('Login error:', error);
      return { success: false, error: 'Network error' };
    }
  };

  const socialLogin = async (authToken: string, authUser: User, stats: UserStats) => {
    setToken(authToken);
    setUser(authUser);
    setUserStats(stats);
    await AsyncStorage.setItem('auth_token', authToken);
    await AsyncStorage.setItem('auth_user', JSON.stringify(authUser));
    await AsyncStorage.setItem('auth_user_stats', JSON.stringify(stats));
  };

  const logout = async () => {
    console.log('Logging out...');
    try {
      if (token) {
        console.log('Calling logout API...');
        const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.LOGOUT}`, {
          method: 'POST',
          headers: {
            'Authorization': `Token ${token}`,
            'Content-Type': 'application/json',
          },
        });
        console.log('Logout API response status:', response.status);
      }
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      // Clear local state regardless of API call success
      console.log('Clearing local auth state...');
      setUser(null);
      setToken(null);
      setUserStats(null);
      try {
        await AsyncStorage.removeItem('auth_token');
        await AsyncStorage.removeItem('auth_user');
        console.log('Auth state cleared successfully');
      } catch (storageError) {
        console.error('Error clearing AsyncStorage:', storageError);
      }
    }
  };

  const updateUserStatsWithToken = async (authToken: string) => {
    try {
      console.log('Updating stats with token:', authToken.substring(0, 10) + '...');
      
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.USER_STATS}`, {
        headers: {
          'Authorization': `Token ${authToken}`,
          'Content-Type': 'application/json',
          'ngrok-skip-browser-warning': 'true',
        },
      });

      console.log('Stats response status:', response.status);
      
      if (response.ok) {
        const responseText = await response.text();
        console.log('Stats response text:', responseText);
        
        try {
          const stats = JSON.parse(responseText);
          setUserStats(stats);
        } catch (parseError) {
          console.error('Failed to parse stats response:', parseError);
          console.error('Response was:', responseText);
        }
      } else {
        console.error('Stats request failed with status:', response.status);
        const errorText = await response.text();
        console.error('Error response:', errorText);
      }
    } catch (error) {
      console.error('Error updating user stats:', error);
    }
  };

  const updateUserStats = async () => {
    const currentToken = token || await AsyncStorage.getItem('auth_token');
    if (currentToken) {
      updateUserStatsWithToken(currentToken);
    }
  };

  const value: AuthContextType = {
    user,
    token,
    userStats,
    isLoading,
    login,
    socialLogin,
    logout,
    updateUserStats,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
