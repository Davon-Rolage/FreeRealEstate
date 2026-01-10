import {Stack} from 'expo-router';
import {useAuth} from '@/contexts/AuthContext';
import PropertyList from '@/components/PropertyList';
import {API_CONFIG} from '@/config/api';
import {StyleSheet, Text, View} from 'react-native';
import {useThemeColors} from '@/hooks/useThemeColors';

export default function FavoritesScreen() {
  const { user, token } = useAuth();
  const colors = useThemeColors();

  // Redirect if not logged in
  if (!user || !token) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <Text style={[styles.message, { color: colors.text }]}>
          Please log in to view your favorite properties
        </Text>
      </View>
    );
  }

  return (
    <>
      <Stack.Screen
        options={{
          title: 'Favorite Properties',
          headerStyle: {
            backgroundColor: colors.background,
          },
          headerTintColor: colors.text,
        }}
      />
      <PropertyList
        endpoint={`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.FAVORITE_PROPERTIES}`}
        authToken={token}
        emptyMessage="No favorite properties yet"
        showAgent={true}
      />
    </>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  message: {
    fontSize: 16,
    textAlign: 'center',
  },
});
