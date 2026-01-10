import React, {useCallback, useEffect, useState, useRef, memo} from 'react';
import {
    ActivityIndicator,
    FlatList,
    Image,
    RefreshControl,
    StyleSheet,
    Text,
    TouchableOpacity,
    View,
    Animated,
} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {useThemeColors} from '@/hooks/useThemeColors';
import {router} from 'expo-router';
import {Ionicons} from '@expo/vector-icons';

export interface Property {
  id: number;
  title: string;
  slug: string;
  description?: string;
  sale_price?: number;
  rent_price?: number;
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

interface PaginatedResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: Property[];
}

interface PropertyListProps {
  endpoint: string;
  authToken?: string;
  emptyMessage?: string;
  showAgent?: boolean;
}

export default function PropertyList({ 
  endpoint, 
  authToken, 
  emptyMessage = "No properties found",
  showAgent = true 
}: PropertyListProps) {
  const [properties, setProperties] = useState<Property[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [next, setNext] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showBackToTop, setShowBackToTop] = useState(false);
  const [backToTopOpacity] = useState(new Animated.Value(0));
  const [backToTopTranslateY] = useState(new Animated.Value(100));
  const colors = useThemeColors();
  const flatListRef = useRef<FlatList>(null);
  const backToTopTimeoutRef = useRef<number | null>(null);

  const fetchProperties = useCallback(async (isRefresh = false, isLoadMore = false) => {
    try {
      if (isLoadMore && !next) return;
      
      const url = isLoadMore && next ? next : endpoint;
      const headers: { [key: string]: string } = {
        'ngrok-skip-browser-warning': 'true',
      };
      
      if (authToken) {
        headers['Authorization'] = `Token ${authToken}`;
        console.log('Sending token:', authToken.substring(0, 20) + '...');
      } else {
        console.log('No authToken available');
      }

      console.log('Fetching from:', url);
      console.log('Headers:', headers);

      const response = await fetch(url, { headers });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data: PaginatedResponse = await response.json();
      
      if (isRefresh || !isLoadMore) {
        setProperties(data.results || []);
      } else {
        setProperties(prev => [...prev, ...(data.results || [])]);
      }
      
      setNext(data.next);
    } catch (err) {
      console.error('Error fetching properties:', err);
      setError('Failed to load properties');
    } finally {
      if (isRefresh) {
        setRefreshing(false);
      } else if (isLoadMore) {
        setLoadingMore(false);
      } else {
        setLoading(false);
      }
    }
  }, [endpoint, authToken]);

  useEffect(() => {
    fetchProperties();
  }, [fetchProperties]);

  const onRefresh = () => {
    setRefreshing(true);
    fetchProperties(true);
  };

  const onEndReached = () => {
    if (next && !loadingMore && !loading) {
      setLoadingMore(true);
      fetchProperties(false, true);
    }
  };

  const handleScroll = (event: any) => {
    const offsetY = event.nativeEvent.contentOffset.y;
    
    // Show back to top button when scrolled down
    if (offsetY > 300) {
      if (!showBackToTop) {
        setShowBackToTop(true);
        // Animate in
        Animated.parallel([
          Animated.timing(backToTopOpacity, {
            toValue: 1,
            duration: 300,
            useNativeDriver: true,
          }),
          Animated.timing(backToTopTranslateY, {
            toValue: 0,
            duration: 300,
            useNativeDriver: true,
          }),
        ]).start();
      }
      
      // Clear existing timeout
      if (backToTopTimeoutRef.current) {
        clearTimeout(backToTopTimeoutRef.current);
      }
      
      // Hide button after 2 seconds
      backToTopTimeoutRef.current = setTimeout(() => {
        // Animate out
        Animated.parallel([
          Animated.timing(backToTopOpacity, {
            toValue: 0,
            duration: 300,
            useNativeDriver: true,
          }),
          Animated.timing(backToTopTranslateY, {
            toValue: 100,
            duration: 300,
            useNativeDriver: true,
          }),
        ]).start(() => {
          setShowBackToTop(false);
        });
      }, 2000);
    }
  };

  const scrollToTop = () => {
    flatListRef.current?.scrollToOffset({ offset: 0, animated: true });
  };

  useEffect(() => {
    return () => {
      // Clear timeout on unmount
      if (backToTopTimeoutRef.current) {
        clearTimeout(backToTopTimeoutRef.current);
      }
    };
  }, []);


  const formatPrice = (property: Property) => {
    if (property.sale_price) {
      return `฿${property.sale_price.toLocaleString()}`;
    } else if (property.rent_price) {
      return `฿${property.rent_price.toLocaleString()}/mo`;
    }
    return 'Price not available';
  };

  // Memoize the property item renderer for better performance
  const PropertyItem = memo(({ item }: { item: Property }) => (
    <TouchableOpacity
      style={[styles.propertyCard, { backgroundColor: colors.card }]}
      onPress={() => router.push(`/property/${item.id}`)}
    >
      {item.images.length > 0 && (
        <View style={styles.imageContainer}>
          <Image 
            source={{ uri: item.images[0] }} 
            style={styles.listingImage}
          />
          {item.availability && (
            <View style={[styles.availabilityBadge, { backgroundColor: item.availability.color }]}>
              <Text style={styles.availabilityText}>{item.availability.name}</Text>
            </View>
          )}
          
          {item.is_featured && (
            <View style={[styles.featuredBadge]}>
              <Ionicons name="star" size={12} color="#000" />
              <Text style={styles.featuredText}>Featured</Text>
            </View>
          )}
        </View>
      )}
      
      <View style={styles.propertyInfo}>
        <Text style={[styles.propertyTitle, { color: colors.text }]} numberOfLines={2}>
          {item.title}
        </Text>
        
        <Text style={[styles.propertyPrice, { color: colors.tint }]}>
          {formatPrice(item)}
        </Text>
        
        {item.address && (
          <Text style={[styles.propertyAddress, { color: colors.textSecondary }]} numberOfLines={1}>
            {item.address}, {item.city}
          </Text>
        )}
        
        <View style={styles.propertyDetails}>
          {item.bedrooms !== undefined && item.bedrooms !== null && (
            <View style={styles.detailItem}>
              <Ionicons name="bed" size={16} color={colors.textSecondary} />
              <Text style={[styles.detailText, { color: colors.textSecondary }]}>
                {item.bedrooms} bed{item.bedrooms > 1 ? 's' : ''}
              </Text>
            </View>
          )}
          
          {item.bathrooms !== undefined && item.bathrooms !== null && (
            <View style={styles.detailItem}>
              <Ionicons name="water" size={16} color={colors.textSecondary} />
              <Text style={[styles.detailText, { color: colors.textSecondary }]}>
                {item.bathrooms} bath{item.bathrooms > 1 ? 's' : ''}
              </Text>
            </View>
          )}
          
          {item.square_meters !== undefined && item.square_meters !== null && (
            <View style={styles.detailItem}>
              <Ionicons name="square" size={16} color={colors.textSecondary} />
              <Text style={[styles.detailText, { color: colors.textSecondary }]}>
                {item.square_meters} m²
              </Text>
            </View>
          )}
        </View>
        
        {showAgent && (
          <View style={[styles.agentSection, { borderTopColor: colors.border }]}>
            <View style={styles.agentRow}>
              <View style={styles.agentInfo}>
                <Text style={[styles.agentLabel, { color: colors.textSecondary }]}>
                  Listed by
                </Text>
                <Text style={[styles.agentName, { color: colors.text }]}>
                  {item.user.first_name && item.user.last_name
                    ? `${item.user.first_name} ${item.user.last_name}`
                    : item.user.username}
                </Text>
              </View>
              <Text style={[styles.listedDate, { color: colors.textSecondary }]}>
                Listed on {new Date(item.listed_date).toLocaleDateString('en-GB')}
              </Text>
            </View>
          </View>
        )}
      </View>
    </TouchableOpacity>
  ));

  // Use the memoized component
  const renderProperty = useCallback(({ item }: { item: Property }) => (
    <PropertyItem item={item} />
  ), [colors, showAgent]);

  if (loading) {
    return (
      <SafeAreaView style={[styles.container, styles.centered, { backgroundColor: colors.background }]} edges={['top']}>
        <ActivityIndicator size="large" color={colors.tint} />
      </SafeAreaView>
    );
  }

  if (error) {
    return (
      <SafeAreaView style={[styles.container, styles.centered, { backgroundColor: colors.background }]} edges={['top']}>
        <Text style={[styles.errorText, { color: colors.error }]}>{error}</Text>
        <TouchableOpacity
          style={[styles.retryButton, { backgroundColor: colors.tint }]}
          onPress={() => {
            setError(null);
            setLoading(true);
            fetchProperties();
          }}
        >
          <Text style={styles.retryButtonText}>Retry</Text>
        </TouchableOpacity>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={[]}>
      <FlatList
        ref={flatListRef}
        data={properties}
        renderItem={renderProperty}
        keyExtractor={(item) => item.id.toString()}
        contentContainerStyle={styles.listContainer}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.tint} />
        }
        onEndReached={onEndReached}
        onEndReachedThreshold={0.5}
        onScroll={handleScroll}
        scrollEventThrottle={16}
        ListFooterComponent={
          loadingMore ? (
            <View style={styles.footerLoader}>
              <ActivityIndicator size="small" color={colors.tint} />
            </View>
          ) : null
        }
        ListEmptyComponent={
          !loading && !error ? (
            <View style={styles.emptyContainer}>
              <Text style={[styles.emptyText, { color: colors.textSecondary }]}>
                {emptyMessage}
              </Text>
            </View>
          ) : null
        }
      />
      
      {/* Back to Top Button */}
      <Animated.View
        style={[
          styles.backToTopButtonContainer,
          {
            opacity: backToTopOpacity,
            transform: [{ translateY: backToTopTranslateY }],
          }
        ]}
      >
        <TouchableOpacity
          style={[styles.backToTopButton, { backgroundColor: colors.tint }]}
          onPress={scrollToTop}
          activeOpacity={0.8}
        >
          <Ionicons name="chevron-up" size={24} color="#fff" />
        </TouchableOpacity>
      </Animated.View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  centered: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  listContainer: {
    padding: 16,
  },
  propertyCard: {
    borderRadius: 12,
    marginBottom: 16,
    overflow: 'hidden',
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
  },
  imageContainer: {
    position: 'relative',
  },
  listingImage: {
    width: '100%',
    height: 200,
  },
  propertyInfo: {
    padding: 16,
  },
  propertyTitle: {
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 4,
  },
  propertyPrice: {
    fontSize: 20,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  propertyAddress: {
    fontSize: 14,
    marginBottom: 12,
  },
  propertyDetails: {
    flexDirection: 'row',
    gap: 16,
    marginBottom: 12,
  },
  detailItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  detailText: {
    fontSize: 14,
  },
  agentSection: {
    borderTopWidth: 1,
    paddingTop: 12,
    marginTop: 8,
  },
  agentRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-end',
  },
  agentInfo: {
    flex: 1,
  },
  agentLabel: {
    fontSize: 12,
    marginBottom: 4,
  },
  agentLink: {
    marginTop: 2,
  },
  agentName: {
    fontSize: 14,
    fontWeight: '500',
  },
  listedDate: {
    fontSize: 12,
    marginLeft: 10,
  },
  featuredBadge: {
    position: 'absolute',
    top: 16,
    right: 16,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 4,
    backgroundColor: '#fbbf24',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  featuredText: {
    color: '#000',
    fontSize: 12,
    fontWeight: '600',
  },
  availabilityBadge: {
    position: 'absolute',
    top: 16,
    left: 16,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
    alignSelf: 'flex-start',
  },
  availabilityText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
  },
  footerLoader: {
    paddingVertical: 20,
    alignItems: 'center',
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingTop: 100,
  },
  emptyText: {
    fontSize: 16,
  },
  errorText: {
    fontSize: 16,
    marginBottom: 16,
  },
  retryButton: {
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
  },
  retryButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  backToTopButton: {
    width: 50,
    height: 50,
    borderRadius: 25,
    justifyContent: 'center',
    alignItems: 'center',
    elevation: 5,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 3.84,
  },
  backToTopButtonContainer: {
    position: 'absolute',
    bottom: 30,
    right: 20,
  },
});
