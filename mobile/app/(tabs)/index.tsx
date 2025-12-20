import React, {useEffect, useState} from 'react';
import {ActivityIndicator, StyleSheet, Text, View} from 'react-native';
import {API_CONFIG} from '../../config/api';
import {useAuth} from '../../contexts/AuthContext';

export default function HomeScreen() {
  const [numberOfProperties, setNumberOfProperties] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { user, userStats, isLoading: authLoading } = useAuth();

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
    }
  };

  if (loading || authLoading) {
    return (
      <View style={styles.container}>
        <ActivityIndicator size="large" color="#007AFF" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {user ? (
        <View style={styles.welcomeContainer}>
          <Text style={styles.welcomeText}>
            Hello, {user.first_name || user.username}!
          </Text>
          <Text style={styles.propertyText}>
            We have {numberOfProperties || 'many'} properties.
          </Text>
          {userStats && (
            <Text style={styles.statsText}>
              You have {userStats.properties_count} properties and {userStats.favorites_count} favorites.
            </Text>
          )}
        </View>
      ) : (
        <Text style={styles.text}>
          Hello! We have {numberOfProperties || 'many'} properties.
        </Text>
      )}
      {error && (
        <Text style={styles.errorText}>
          Using demo data
        </Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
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
    color: '#666',
    textAlign: 'center',
  },
  text: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  errorText: {
    fontSize: 12,
    color: '#FF6B6B',
    marginTop: 8,
  },
});
