import React, {useEffect, useState} from 'react';
import {ActivityIndicator, RefreshControl, ScrollView, StyleSheet, Text, View} from 'react-native';
import {API_CONFIG} from '../../config/api';
import {useAuth} from '../../contexts/AuthContext';
import {useThemeColors} from '../../hooks/useThemeColors';

export default function HomeScreen() {
  const [numberOfProperties, setNumberOfProperties] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { user, userStats, isLoading: authLoading, updateUserStats } = useAuth();
  const colors = useThemeColors();

  useEffect(() => {
    fetchPropertyCount();
  }, []);

  const fetchPropertyCount = async () => {
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.PROPERTY_COUNT}`, {
        headers: {
          'ngrok-skip-browser-warning': 'true',
        },
      });
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json();
      setNumberOfProperties(data.count);
    } catch (err) {
      console.error('Error fetching property count:', err);
      setError('Failed to load property count');
      // Fallback to hardcoded number for demo
      setNumberOfProperties(null);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = async () => {
    setRefreshing(true);
    // Refresh both property count and user stats
    await Promise.all([
      fetchPropertyCount(),
      user ? updateUserStats() : Promise.resolve()
    ]);
  };

  if (loading || authLoading) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <ActivityIndicator size="large" color={colors.tint} />
      </View>
    );
  }

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollContent}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.tint} />
      }
    >
      {user ? (
        <View style={styles.welcomeContainer}>
          <Text style={[styles.welcomeText, { color: colors.text }]}>
            Hello, {user.first_name || user.username}!
          </Text>
          <Text style={[styles.propertyText, { color: colors.textSecondary }]}>
            We have {numberOfProperties || 'many'} properties.
          </Text>
          {userStats && (
            <Text style={[styles.statsText, { color: colors.textSecondary }]}>
              You have {userStats.properties_count} properties and {userStats.favorites_count} favorites.
            </Text>
          )}
        </View>
      ) : (
        <Text style={[styles.text, { color: colors.text }]}>
          Hello! We have {numberOfProperties || 'many'} properties.
        </Text>
      )}
      {error && (
        <Text style={[styles.errorText, { color: colors.error }]}>
          Using demo data
        </Text>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  welcomeContainer: {
    alignItems: 'center',
  },
  welcomeText: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 10,
  },
  propertyText: {
    fontSize: 18,
    marginBottom: 10,
  },
  statsText: {
    fontSize: 16,
    textAlign: 'center',
  },
  text: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  errorText: {
    fontSize: 12,
    marginTop: 8,
  },
});
