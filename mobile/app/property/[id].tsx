import React, {useEffect, useState} from 'react';
import {
    ActivityIndicator,
    Dimensions,
    Image,
    ScrollView,
    StyleSheet,
    Text,
    TouchableOpacity,
    View,
} from 'react-native';
import {API_CONFIG} from '../../config/api';
import {useThemeColors} from '../../hooks/useThemeColors';
import {useAuth} from '../../contexts/AuthContext';
import {router, useLocalSearchParams, useNavigation} from 'expo-router';
import {Ionicons} from '@expo/vector-icons';
import {badgeStyles} from '../../styles/badges';

const { width: screenWidth } = Dimensions.get('window');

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
  is_favorited?: boolean;
  favorite_notes?: string;
}

export default function PropertyDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const [property, setProperty] = useState<Property | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentImageIndex, setCurrentImageIndex] = useState(0);
  const colors = useThemeColors();
  const { user, token } = useAuth();
  const navigation = useNavigation();

  const fetchProperty = async () => {
    try {
      const headers: { [key: string]: string } = {
        'ngrok-skip-browser-warning': 'true',
      };
      
      if (token) {
        headers['Authorization'] = `Token ${token}`;
        console.log('Sending token for property detail:', token.substring(0, 20) + '...');
      } else {
        console.log('No token available for property detail');
      }
      
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.PROPERTY_DETAIL(parseInt(id))}`, {
        headers,
      });
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json();
      setProperty(data);
      // Set navigation title to property title
      navigation.setOptions({ title: data.title });
    } catch (err) {
      console.error('Error fetching property:', err);
      setError('Failed to load property details');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (id) {
      fetchProperty();
    }
  }, [id, token]);

  const renderImageIndicator = () => {
    if (!property?.images || property.images.length <= 1) return null;
    
    return (
      <View style={styles.imageIndicatorContainer}>
        {property.images.map((_, index) => (
          <View
            key={index}
            style={[
              styles.indicator,
              index === currentImageIndex && { backgroundColor: colors.tint },
            ]}
          />
        ))}
      </View>
    );
  };

  const isOwner = user && property && user.id === property.user.id;

  if (loading) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <ActivityIndicator size="large" color={colors.tint} />
      </View>
    );
  }

  if (error || !property) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <Text style={[styles.errorText, { color: colors.error }]}>{error || 'Property not found'}</Text>
      </View>
    );
  }

  return (
    <ScrollView style={[styles.container, { backgroundColor: colors.background }]}>
      <View style={styles.imageSection}>
        <ScrollView
          horizontal
          pagingEnabled
          showsHorizontalScrollIndicator={false}
          onMomentumScrollEnd={(e) => {
            const index = Math.round(e.nativeEvent.contentOffset.x / screenWidth);
            setCurrentImageIndex(index);
          }}
        >
          {property.images && property.images.length > 0 ? (
            property.images.map((image, index) => (
              <Image key={index} source={{ uri: image }} style={styles.mainImage} resizeMode="cover" />
            ))
          ) : (
            <View style={[styles.mainImage, styles.noImage, { backgroundColor: colors.inputBackground }]}>
              <Text style={[styles.noImageText, { color: colors.textSecondary }]}>No Images</Text>
            </View>
          )}
        </ScrollView>
        {renderImageIndicator()}
      </View>

      <View style={[styles.content, { backgroundColor: colors.card }]}>
        <View style={styles.header}>
          <View style={styles.titleSection}>
            <Text style={[styles.title, { color: colors.text }]}>{property.title}</Text>
            {property.property_type && (
              <Text style={[styles.propertyType, { color: colors.textSecondary }]}>
                {property.property_type.name}
              </Text>
            )}
          </View>
          <View style={badgeStyles.badges}>
            {property.availability && (
              <View style={[badgeStyles.availabilityBadge, { backgroundColor: property.availability.color }]}>
                <Text style={badgeStyles.availabilityText}>{property.availability.name}</Text>
              </View>
            )}
            {property.is_featured && (
              <View style={badgeStyles.featuredBadge}>
                <Ionicons name="star" size={14} color="#000" style={badgeStyles.featuredStar} />
                <Text style={badgeStyles.featuredText}>Featured</Text>
              </View>
            )}
          </View>
        </View>

        <View style={styles.priceSection}>
          {property.sale_price && (
            <Text style={[styles.price, { color: colors.success }]}>
              ฿{property.sale_price.toLocaleString()}
            </Text>
          )}
          {property.rental_price && (
            <Text style={[styles.price, { color: colors.tint }]}>
              ฿{property.rental_price.toLocaleString()}/mo{property.minimum_lease_months ? ` (min ${property.minimum_lease_months} months)` : ''}
            </Text>
          )}
        </View>

        <View style={styles.detailsGrid}>
          {property.bedrooms && (
            <View style={styles.detailItem}>
              <Ionicons name="bed" size={20} color={colors.textSecondary} />
              <Text style={[styles.detailText, { color: colors.text }]}>
                {property.bedrooms} {property.bedrooms === 1 ? 'Bedroom' : 'Bedrooms'}
              </Text>
            </View>
          )}
          {property.bathrooms && (
            <View style={styles.detailItem}>
              <Ionicons name="water" size={20} color={colors.textSecondary} />
              <Text style={[styles.detailText, { color: colors.text }]}>
                {property.bathrooms} {property.bathrooms === 1 ? 'Bathroom' : 'Bathrooms'}
              </Text>
            </View>
          )}
          {property.square_meters && (
            <View style={styles.detailItem}>
              <Ionicons name="square" size={20} color={colors.textSecondary} />
              <Text style={[styles.detailText, { color: colors.text }]}>
                {property.square_meters} m²
              </Text>
            </View>
          )}
          {property.parking_spaces && (
            <View style={styles.detailItem}>
              <Ionicons name="car" size={20} color={colors.textSecondary} />
              <Text style={[styles.detailText, { color: colors.text }]}>
                {property.parking_spaces} {property.parking_spaces === 1 ? 'Parking' : 'Parkings'}
              </Text>
            </View>
          )}
        </View>

        <View style={styles.amenities}>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>Amenities</Text>
          <View style={styles.amenitiesGrid}>
            {property.garage && (
              <View style={styles.amenity}>
                <Ionicons name="home" size={20} color={colors.tint} />
                <Text style={[styles.amenityText, { color: colors.text }]}>Garage</Text>
              </View>
            )}
            {property.pool && (
              <View style={styles.amenity}>
                <Ionicons name="water" size={20} color={colors.tint} />
                <Text style={[styles.amenityText, { color: colors.text }]}>Pool</Text>
              </View>
            )}
            {property.garden && (
              <View style={styles.amenity}>
                <Ionicons name="leaf" size={20} color={colors.tint} />
                <Text style={[styles.amenityText, { color: colors.text }]}>Garden</Text>
              </View>
            )}
            {property.furnished && (
              <View style={styles.amenity}>
                <Ionicons name="cube" size={20} color={colors.tint} />
                <Text style={[styles.amenityText, { color: colors.text }]}>Furnished</Text>
              </View>
            )}
            {property.pet_friendly && (
              <View style={styles.amenity}>
                <Ionicons name="paw" size={20} color={colors.tint} />
                <Text style={[styles.amenityText, { color: colors.text }]}>Pet Friendly</Text>
              </View>
            )}
          </View>
        </View>

        {property.description && (
          <View style={styles.description}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Description</Text>
            <Text style={[styles.descriptionText, { color: colors.textSecondary }]}>
              {property.description}
            </Text>
          </View>
        )}

        <View style={styles.location}>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>Location</Text>
          <Text style={[styles.locationText, { color: colors.textSecondary }]}>
            {[property.address, property.city, property.state, property.postal_code, property.country]
              .filter(Boolean)
              .join(', ')}
          </Text>
        </View>

        <TouchableOpacity 
          style={styles.ownerSection}
          onPress={() => router.push(`/property/agent/${property.user.id}`)}
          activeOpacity={0.7}
        >
          <Text style={[styles.sectionTitle, { color: colors.text }]}>Listed by</Text>
          <View style={styles.ownerInfo}>
            <View style={styles.ownerDetails}>
              <Text style={[styles.ownerName, { color: colors.text }]}>
                {property.user.first_name} {property.user.last_name || property.user.username}
              </Text>
              <Text style={[styles.ownerUsername, { color: colors.textSecondary }]}>
                @{property.user.username}
              </Text>
            </View>
            <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} />
          </View>
        </TouchableOpacity>

        <View style={styles.stats}>
          <Text style={[styles.statItem, { color: colors.textSecondary }]}>
            Listed: {new Date(property.listed_date).toLocaleDateString('en-GB')}
          </Text>
          {isOwner && (
            <Text style={[styles.statItem, { color: colors.textSecondary }]}>
              Views: {property.view_count}
            </Text>
          )}
        </View>

        {isOwner && (
          <View style={[styles.ownerNote, { backgroundColor: colors.inputBackground }]}>
            <Ionicons name="information-circle" size={20} color={colors.textSecondary} />
            <Text style={[styles.ownerNoteText, { color: colors.textSecondary }]}>
              Cannot edit property in mobile version
            </Text>
          </View>
        )}
        {property.is_favorited && property.favorite_notes && (
          <View style={[styles.notesSection, { backgroundColor: colors.card }]}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>My Notes</Text>
            <Text style={[styles.notesText, { color: colors.textSecondary }]}>
              {property.favorite_notes}
            </Text>
          </View>
        )}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  imageSection: {
    position: 'relative',
    height: 300,
  },
  mainImage: {
    width: screenWidth,
    height: 300,
  },
  noImage: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  noImageText: {
    fontSize: 16,
  },
  imageIndicatorContainer: {
    position: 'absolute',
    bottom: 10,
    left: 0,
    right: 0,
    flexDirection: 'row',
    justifyContent: 'center',
    gap: 8,
  },
  indicator: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: 'rgba(255, 255, 255, 0.5)',
  },
  backButton: {
    position: 'absolute',
    top: 40,
    left: 20,
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  content: {
    padding: 20,
    marginTop: -20,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 16,
  },
  titleSection: {
    flex: 1,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  propertyType: {
    fontSize: 16,
    fontStyle: 'italic',
  },
  priceSection: {
    marginBottom: 20,
  },
  price: {
    fontSize: 22,
    fontWeight: 'bold',
  },
  detailsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 20,
    marginBottom: 24,
  },
  detailItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    width: '45%',
  },
  detailText: {
    fontSize: 16,
  },
  amenities: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 12,
  },
  amenitiesGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 16,
  },
  amenity: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    width: '30%',
  },
  amenityText: {
    fontSize: 14,
  },
  description: {
    marginBottom: 24,
  },
  descriptionText: {
    fontSize: 16,
    lineHeight: 24,
  },
  location: {
    marginBottom: 24,
  },
  locationText: {
    fontSize: 16,
    lineHeight: 24,
  },
  ownerSection: {
    marginBottom: 24,
  },
  ownerInfo: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  ownerDetails: {},
  ownerName: {
    fontSize: 16,
    fontWeight: '600',
  },
  ownerUsername: {
    fontSize: 14,
  },
  yearBuilt: {
    fontSize: 14,
    fontStyle: 'italic',
  },
  stats: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 24,
  },
  statItem: {
    fontSize: 14,
  },
  ownerNote: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    padding: 12,
    borderRadius: 8,
    marginBottom: 20,
  },
  ownerNoteText: {
    fontSize: 14,
    fontStyle: 'italic',
  },
  notesSection: {
    marginBottom: 16,
    padding: 20,
    borderRadius: 12,
  },
  notesText: {
    fontSize: 16,
    lineHeight: 24,
    fontStyle: 'italic',
  },
  errorText: {
    fontSize: 16,
    textAlign: 'center',
    marginTop: 50,
  },
});
