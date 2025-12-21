import React, {useEffect, useState} from 'react';
import {ActivityIndicator, FlatList, Image, RefreshControl, StyleSheet, Text, View,} from 'react-native';
import {API_CONFIG} from '../../config/api';
import {useThemeColors} from '../../hooks/useThemeColors';

interface Property {
  id: number;
  title: string;
  sale_price: number;
  rental_price: number;
  address: string;
  images: string[];
}

export default function PropertiesScreen() {
  const [properties, setProperties] = useState<Property[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const colors = useThemeColors();

  const fetchProperties = async () => {
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}/properties/api/properties/`, {
        headers: {
          'ngrok-skip-browser-warning': 'true',
        },
      });
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json();
      setProperties(data.results || data);
    } catch (err) {
      console.error('Error fetching properties:', err);
      setError('Failed to load properties');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchProperties();
  }, []);

  const onRefresh = () => {
    setRefreshing(true);
    fetchProperties();
  };

  const renderProperty = ({ item }: { item: Property }) => (
    <View style={[styles.propertyCard, { backgroundColor: colors.card }]}>
      {item.images && item.images.length > 0 ? (
        <Image
          source={{ uri: item.images[0] }}
          style={styles.propertyImage}
          resizeMode="cover"
        />
      ) : (
        <View style={[styles.propertyImage, styles.noImage, { backgroundColor: colors.inputBackground }]}>
          <Text style={[styles.noImageText, { color: colors.textSecondary }]}>No Image</Text>
        </View>
      )}
      <View style={styles.propertyInfo}>
        <Text style={[styles.propertyTitle, { color: colors.text }]}>{item.title}</Text>
        {item.sale_price ? (
          <Text style={[styles.propertySalePrice, { color: colors.success }]}>฿{item.sale_price.toLocaleString()}</Text>
        ) : null}
        {item.rental_price ? (
          <Text style={[styles.propertyRentalPrice, { color: colors.tint }]}>฿{item.rental_price.toLocaleString()}/mo</Text>
        ) : null}
        <Text style={[styles.propertyAddress, { color: colors.textSecondary }]}>{item.address}</Text>
      </View>
    </View>
  );

  if (loading) {
    return (
      <View style={[styles.centered, { backgroundColor: colors.background }]}>
        <ActivityIndicator size="large" color={colors.tint} />
      </View>
    );
  }

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      {error && (
        <View style={[styles.errorContainer, { backgroundColor: colors.error + '20' }]}>
          <Text style={[styles.errorText, { color: colors.error }]}>{error}</Text>
        </View>
      )}
      <FlatList
        data={properties}
        renderItem={renderProperty}
        keyExtractor={(item) => item.id.toString()}
        contentContainerStyle={styles.list}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.tint} />
        }
        ListEmptyComponent={
          <View style={styles.centered}>
            <Text style={[styles.emptyText, { color: colors.textSecondary }]}>No properties available</Text>
          </View>
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  list: {
    padding: 16,
  },
  propertyCard: {
    borderRadius: 12,
    marginBottom: 16,
    overflow: 'hidden',
    elevation: 3,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
  },
  propertyImage: {
    width: '100%',
    height: 200,
  },
  noImage: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  noImageText: {
    fontSize: 16,
  },
  propertyInfo: {
    padding: 16,
  },
  propertyTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  propertySalePrice: {
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 4,
  },
    propertyRentalPrice: {
      fontSize: 14,
      fontWeight: '600',
      marginBottom: 4,
  },
  propertyAddress: {
    fontSize: 14,
  },
  errorContainer: {
    padding: 16,
    margin: 16,
    borderRadius: 8,
  },
  errorText: {
    textAlign: 'center',
  },
  emptyText: {
    fontSize: 16,
  },
});