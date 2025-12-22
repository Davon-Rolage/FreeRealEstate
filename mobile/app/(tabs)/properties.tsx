import React, {useEffect, useState} from 'react';
import {
    ActivityIndicator,
    FlatList,
    Image,
    RefreshControl,
    StyleSheet,
    Text,
    TouchableOpacity,
    View,
} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {API_CONFIG} from '../../config/api';
import {useThemeColors} from '../../hooks/useThemeColors';
import {router} from 'expo-router';
import {Ionicons} from '@expo/vector-icons';
import {badgeStyles} from '../../styles/badges';

interface Property {
  id: number;
  title: string;
  slug: string;
  description?: string;
  sale_price?: number;
  rental_price?: number;
  minimum_lease_months?: number;
  address?: string;
  city?: string;
  state?: string;
  postal_code?: string;
  country?: string;
  images: string[];
  property_type?: {
    id: number;
    name: string;
    icon?: string;
  };
  availability?: {
    id: number;
    name: string;
    code: string;
    color: string;
  };
  bedrooms?: number;
  bathrooms?: number;
  square_meters?: number;
  year_built?: number;
  parking_spaces?: number;
  garage: boolean;
  pool: boolean;
  garden: boolean;
  furnished: boolean;
  pet_friendly: boolean;
  is_public: boolean;
  is_featured: boolean;
  is_active: boolean;
  listed_date: string;
  view_count: number;
  user: {
    id: number;
    username: string;
    first_name?: string;
    last_name?: string;
  };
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
    <TouchableOpacity 
      style={[styles.propertyCard, { backgroundColor: colors.card }]}
      onPress={() => router.push(`/property/${item.id}`)}
      activeOpacity={0.7}
    >
      <View style={styles.imageContainer}>
        {item.images && item.images.length > 0 ? (
          <TouchableOpacity onPress={() => router.push(`/property/${item.id}`)} activeOpacity={0.8}>
            <Image
              source={{ uri: item.images[0] }}
              style={styles.propertyImage}
              resizeMode="cover"
            />
          </TouchableOpacity>
        ) : (
          <View style={[styles.propertyImage, styles.noImage, { backgroundColor: colors.inputBackground }]}>
            <Text style={[styles.noImageText, { color: colors.textSecondary }]}>No Image</Text>
          </View>
        )}
        {item.availability && (
          <View style={[badgeStyles.availabilityBadge, { backgroundColor: item.availability.color, position: 'absolute', top: 10, left: 10 }]}>
            <Text style={badgeStyles.availabilityText}>{item.availability.name}</Text>
          </View>
        )}
        {item.is_featured && (
          <View style={[badgeStyles.featuredBadge, { position: 'absolute', top: 10, right: 10 }]}>
              <Ionicons name="star" size={14} color="#000" style={badgeStyles.featuredStar} />
            <Text style={badgeStyles.featuredText}>Featured</Text>
          </View>
        )}
      </View>
      <View style={styles.propertyInfo}>
        <TouchableOpacity onPress={() => router.push(`/property/${item.id}`)} activeOpacity={0.8}>
          <Text style={[styles.propertyTitle, { color: colors.text }]}>{item.title}</Text>
        </TouchableOpacity>
        {item.property_type && (
          <Text style={[styles.propertyType, { color: colors.textSecondary }]}>
            {item.property_type.name}
          </Text>
        )}
        <View style={styles.propertyDetails}>
          {item.bedrooms && (
            <Text style={[styles.detailItem, { color: colors.text }]}>
              {item.bedrooms} bed{item.bedrooms > 1 ? 's' : ''}
            </Text>
          )}
          {item.bathrooms && (
            <Text style={[styles.detailItem, { color: colors.text }]}>
              {item.bathrooms} bath{item.bathrooms > 1 ? 's' : ''}
            </Text>
          )}
          {item.square_meters && (
            <Text style={[styles.detailItem, { color: colors.text }]}>
              {item.square_meters} m²
            </Text>
          )}
        </View>
        {item.sale_price ? (
          <Text style={[styles.propertySalePrice, { color: colors.success }]}>฿{item.sale_price.toLocaleString()}</Text>
        ) : null}
        {item.rental_price ? (
          <Text style={[styles.propertyRentalPrice, { color: colors.tint }]}>฿{item.rental_price.toLocaleString()}/mo</Text>
        ) : null}
        <Text style={[styles.propertyAddress, { color: colors.textSecondary }]}>{item.address}</Text>
      </View>
    </TouchableOpacity>
  );

  if (loading) {
    return (
      <View style={[styles.centered, { backgroundColor: colors.background }]}>
        <ActivityIndicator size="large" color={colors.tint} />
      </View>
    );
  }

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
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
    </SafeAreaView>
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
  imageContainer: {
    position: 'relative',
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
    marginBottom: 4,
  },
  propertyType: {
    fontSize: 14,
    marginBottom: 8,
    fontStyle: 'italic',
  },
  propertyDetails: {
    flexDirection: 'row',
    marginBottom: 8,
    gap: 12,
  },
  detailItem: {
    fontSize: 14,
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