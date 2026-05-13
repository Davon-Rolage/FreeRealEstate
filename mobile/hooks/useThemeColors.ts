import {useTheme} from '../contexts/ThemeContext';

export function useThemeColors() {
  const { colorScheme } = useTheme();
  
  const colors = {
    light: {
      background: '#f5f5f5',
      card: '#ffffff',
      text: '#000000',
      textSecondary: '#555555',
      border: '#dddddd',
      tint: '#007AFF',
      tabBackground: '#ffffff',
      tabBarInactive: '#8E8E93',
      inputBackground: '#f9f9f9',
      error: '#FF3B30',
      success: '#2f801b',
      info: '#5AC8FA',
      warning: '#FF9500',
    },
    dark: {
      background: '#121212',
      card: '#1E1E1E',
      text: '#ffffff',
      textSecondary: '#aaaaaa',
      border: '#333333',
      tint: '#007AFF',
      tabBackground: '#1E1E1E',
      tabBarInactive: '#8E8E93',
      inputBackground: '#2a2a2a',
      error: '#FF453A',
      success: '#30D158',
      info: '#5AC8FA',
      warning: '#FF9500',
    },
  };

  return colors[colorScheme];
}
