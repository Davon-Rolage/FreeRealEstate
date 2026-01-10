import {Stack} from 'expo-router';
import {useAuth} from '@/contexts/AuthContext';
import PropertyList from '@/components/PropertyList';
import {API_CONFIG} from '@/config/api';
import {StyleSheet, Text, View} from 'react-native';
import {useThemeColors} from '@/hooks/useThemeColors';

export default function MyListingsScreen() {
  const { user, token } = useAuth();
  const colors = useThemeColors();

  // Redirect if not logged in or not an agent
  if (!user || !token) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <Text style={[styles.message, { color: colors.text }]}>
          Please log in to view your listings
        </Text>
      </View>
    );
  }

  if (!(user.is_agent || user.is_superuser)) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <Text style={[styles.message, { color: colors.text }]}>
          This feature is only available for real estate agents
        </Text>
      </View>
    );
  }

  return (
    <>
      <Stack.Screen
        options={{
          title: 'My Properties',
          headerStyle: {
            backgroundColor: colors.background,
          },
          headerTintColor: colors.text,
        }}
      />
      <PropertyList
        endpoint={`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.MY_PROPERTIES}`}
        authToken={token}
        emptyMessage="You haven't listed any properties yet"
        showAgent={false}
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
